"use strict";

/**
 * ops/render-dependabot.js renders a consumer's .github/dependabot.yml from
 * the fragments in policies/dependabot/, the consumer's root shape, and the
 * vendored Core list of Core-owned tools (ADR
 * docs/adr/0019-dependabot-managed-rendered.md).
 *
 * Every fixture under ops/fixtures/dependabot/ is rendered twice and compared
 * byte for byte with its golden. The ecosystem set, the Core-owned ignores,
 * the Core / SDK / .github action ignores and the absence of labels are
 * asserted on top of the bytes, so a regenerated golden cannot quietly drop
 * one. A tampered vendored list and a missing shape both throw.
 *
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-render-dependabot.js
 */
const assert = require("node:assert");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const {
	SOURCE_RECORD,
	shapeFromRoot,
	shapeOfDirectory,
	probeRepoShape,
	loadCoreOwnedNames,
	renderDependabot,
	renderedEcosystems,
	HASH_PINNED_PIP_OVERRIDES,
	hashPinnedOverride,
} = require("./render-dependabot.js");
const {
	buildSeedPayload,
	renderDependabot: reexported,
} = require("./build-seed-payload.js");

// Sets one named property on an Error. Explicit assignment, not Object.assign:
// Core's Semgrep gate (prototype-pollution) flags every two-argument call.
const errorWith = (err, key, value) => {
	err[key] = value;
	return err;
};

const root = path.resolve(__dirname, "..");
const FIXTURES = "ops/fixtures/dependabot";
const ACTION_IGNORES = [
	"Quantum-L9/.github*",
	"Quantum-L9/l9-ci-core*",
	"Quantum-L9/l9-ci-sdk*",
];
// Safe-only (ADR-0019 revision 2026-11-11): every ecosystem ignores every
// semver-major bump, as the last entry of its ignore list.
const MAJOR_RULE =
	/ {6}- dependency-name: "\*"\n {8}update-types: \["version-update:semver-major"\]\n {4}groups:/;
// Ecosystems whose Core-owned names are ignored in the render.
const CORE_IGNORE_ECOSYSTEMS = ["uv", "pip", "npm", "pre-commit"];
// The renderer sorts in code-unit order; the assertions use the same order.
const byCodeUnit = (a, b) => {
	if (a < b) return -1;
	return a > b ? 1 : 0;
};

// What each fixture must render, independently of its golden bytes.
const EXPECTED_ECOSYSTEMS = {
	"actions-only": ["github-actions"],
	uv: ["github-actions", "uv"],
	"pip-only": ["github-actions", "pip"],
	// gate_sdk's shape: a PEP 621 pyproject.toml with no lock or requirements
	// still gets pip, or a restore would delete its pip entry.
	"pep621-only": ["github-actions", "pip"],
	"uv-pre-commit": ["github-actions", "uv", "pre-commit"],
	// Node repositories (npm, yarn, pnpm) keep their npm entry on restore.
	"npm-only": ["github-actions", "npm"],
	"uv-npm": ["github-actions", "uv", "npm"],
};

/** Split a render into its `updates:` entries, keyed by package-ecosystem. */
function entries(yml) {
	const blocks = yml.split(/\n(?= {2}- package-ecosystem: )/).slice(1);
	return Object.fromEntries(
		blocks.map((b) => {
			const ecosystem = b.match(/^ {2}- package-ecosystem: (\S+)/)[1];
			// Named ignores only: the safe-only majors rule ("*" + update-types)
			// is asserted separately, as MAJOR_RULE.
			const ignores = [...b.matchAll(/^ {6}- dependency-name: "([^"]+)"$/gm)]
				.map((m) => m[1])
				.filter((n) => n !== "*");
			return [ecosystem, { text: b, ignores }];
		}),
	);
}

/** A read-only fs view of this checkout with some files replaced. */
const fsWith = (replace) => ({
	...fs,
	readFileSync: (p, enc) => {
		if (!(p in replace)) return fs.readFileSync(p, enc);
		return enc ? replace[p] : Buffer.from(replace[p]);
	},
});

const origCwd = process.cwd();
process.chdir(root);

(async () => {
	const owned = loadCoreOwnedNames(fs);
	const fixtures = fs
		.readdirSync(FIXTURES, { withFileTypes: true })
		.filter((d) => d.isDirectory())
		.map((d) => d.name)
		.sort(byCodeUnit);
	assert.deepStrictEqual(
		fixtures,
		Object.keys(EXPECTED_ECOSYSTEMS).sort(byCodeUnit),
		"every fixture is asserted, and every asserted fixture exists",
	);

	for (const name of fixtures) {
		const spec = JSON.parse(
			fs.readFileSync(`${FIXTURES}/${name}/root.json`, "utf8"),
		);
		const shape = shapeFromRoot({
			names: spec.names,
			pyprojectText: spec.pyproject ?? null,
		});
		const first = renderDependabot({ fs, shape });
		const second = renderDependabot({ fs, shape });
		assert.strictEqual(first, second, `${name}: two renders differ`);
		assert.strictEqual(
			first,
			fs.readFileSync(`${FIXTURES}/${name}/expected.yml`, "utf8"),
			`${name}: render differs from its golden`,
		);
		assert.ok(
			first.endsWith("\n") && !first.endsWith("\n\n"),
			`${name}: exactly one trailing newline`,
		);
		assert.ok(!first.includes("\r"), `${name}: LF only`);
		assert.doesNotMatch(
			first,
			/labels:/,
			`${name}: no labels (issue #132: missing labels fail PR creation)`,
		);
		assert.doesNotMatch(
			first,
			/\d{4}-\d{2}-\d{2}|[0-9a-f]{40}/,
			`${name}: no timestamp or sha in the render`,
		);

		const byEcosystem = entries(first);
		assert.deepStrictEqual(
			Object.keys(byEcosystem),
			EXPECTED_ECOSYSTEMS[name],
			`${name}: ecosystem set`,
		);
		assert.deepStrictEqual(
			renderedEcosystems(shape),
			EXPECTED_ECOSYSTEMS[name],
		);
		assert.deepStrictEqual(
			byEcosystem["github-actions"].ignores,
			ACTION_IGNORES,
			`${name}: Core/SDK/.github action pins are not Dependabot's`,
		);
		for (const ecosystem of CORE_IGNORE_ECOSYSTEMS) {
			if (!byEcosystem[ecosystem]) continue;
			const want = owned[ecosystem];
			assert.ok(want?.length, `${ecosystem}: Core lists no owned names`);
			assert.deepStrictEqual(
				byEcosystem[ecosystem].ignores,
				want,
				`${name}: ${ecosystem} ignores every Core-owned name, sorted`,
			);
		}
		for (const entry of Object.values(byEcosystem)) {
			assert.match(
				entry.text,
				MAJOR_RULE,
				`${name}: every ecosystem ignores semver-major bumps (safe-only)`,
			);
			assert.match(entry.text, /open-pull-requests-limit: 2\n/);
			assert.match(entry.text, /prefix: "chore\(deps\)"\n/);
			assert.match(entry.text, /cooldown:\n {6}default-days: 7\n/);
			assert.match(entry.text, /interval: weekly\n {6}day: monday\n/);
		}
		console.log(
			`ok: ${name} — golden bytes, idempotent, ecosystems ${EXPECTED_ECOSYSTEMS[name].join("+")}`,
		);
	}

	// The Core-owned names come straight from the vendored list: every name in
	// every rendered ecosystem, and nothing a non-dependency lock key names.
	const vendored = JSON.parse(
		fs.readFileSync("policies/vendor/l9-ci-core/core-owned-tools.json", "utf8"),
	);
	for (const ecosystem of CORE_IGNORE_ECOSYSTEMS) {
		const fromCore = [
			...new Set(
				vendored.tools.flatMap((t) => t.ecosystems?.[ecosystem] || []),
			),
		].sort(byCodeUnit);
		assert.deepStrictEqual(
			owned[ecosystem],
			fromCore,
			`${ecosystem}: derived names drift from the vendored list`,
		);
	}
	for (const key of Object.keys(vendored.non_dependency_lock_keys)) {
		for (const ecosystem of CORE_IGNORE_ECOSYSTEMS) {
			assert.ok(
				!owned[ecosystem].includes(key),
				`${key} is a lock key, not a ${ecosystem} dependency`,
			);
		}
	}

	// The vendored bytes are pinned: a tampered list throws, it never renders.
	const record = JSON.parse(fs.readFileSync(SOURCE_RECORD, "utf8"));
	assert.strictEqual(
		crypto
			.createHash("sha256")
			.update(fs.readFileSync(record.vendored_at))
			.digest("hex"),
		record.sha256,
	);
	assert.match(record.commit, /^[0-9a-f]{40}$/);
	const tampered = fs
		.readFileSync(record.vendored_at, "utf8")
		.replace('"ruff"', '"ruff-renamed"');
	assert.throws(
		() =>
			renderDependabot({
				fs: fsWith({ [record.vendored_at]: tampered }),
				shape: shapeFromRoot({ names: ["uv.lock"] }),
			}),
		/sha256 [0-9a-f]{64} does not match/,
	);
	console.log(
		"ok: sha-mismatch-throws — a vendored list that does not match its recorded digest is refused",
	);

	// No shape, no render; a malformed shape is not a shape.
	for (const shape of [
		undefined,
		null,
		{},
		{ uvLock: "yes", requirements: [], pep621: false, preCommit: false },
		{
			uvLock: false,
			requirements: "requirements.txt",
			pep621: false,
			preCommit: false,
		},
	]) {
		assert.throws(
			() => renderDependabot({ fs, shape }),
			/shape/,
			`rendered for shape ${JSON.stringify(shape)}`,
		);
	}
	assert.throws(
		() => shapeFromRoot({ names: ["pyproject.toml"] }),
		/pyproject\.toml is listed/,
	);
	assert.throws(() => shapeFromRoot({}), /names/);
	console.log(
		"ok: no-shape-throws — a missing or malformed shape is refused, never defaulted to github-actions only",
	);

	// Shape rules beyond the fixtures.
	assert.strictEqual(
		shapeFromRoot({
			names: ["pyproject.toml"],
			pyprojectText: '[tool.poetry]\nname = "x"\n',
		}).pep621,
		false,
		"a pyproject.toml without a [project] table is not PEP 621",
	);
	assert.deepStrictEqual(
		renderedEcosystems(
			shapeFromRoot({
				names: ["pyproject.toml"],
				pyprojectText: "[tool.poetry]\n",
			}),
		),
		["github-actions"],
	);
	assert.deepStrictEqual(
		shapeFromRoot({
			names: [
				"requirements.in",
				"requirements-dev.txt",
				"requirements.txt",
				"dev-requirements.txt",
			],
		}).requirements,
		["requirements-dev.txt", "requirements.txt"],
	);
	// uv wins over pip: a uv repo's requirements.txt pins are updated by the uv ecosystem.
	assert.deepStrictEqual(
		renderedEcosystems(
			shapeFromRoot({ names: ["uv.lock", "requirements.txt"] }),
		),
		["github-actions", "uv"],
	);
	console.log(
		"ok: shape rules — [project] table, root requirements*.txt, uv over pip",
	);

	// The remote probe: directories are not files, pyproject.toml is read only
	// when listed, and a listed but unreadable pyproject.toml throws.
	const reads = [];
	const probed = await probeRepoShape({
		listRoot: async () => [
			{ name: "uv.lock", type: "dir" },
			{ name: "pyproject.toml", type: "file" },
			{ name: ".pre-commit-config.yaml", type: "file" },
		],
		readText: async (p) => {
			reads.push(p);
			return '[project]\nname = "x"\n';
		},
	});
	assert.deepStrictEqual(reads, ["pyproject.toml"]);
	assert.deepStrictEqual(renderedEcosystems(probed), [
		"github-actions",
		"pip",
		"pre-commit",
	]);
	await assert.rejects(
		probeRepoShape({
			listRoot: async () => [{ name: "pyproject.toml", type: "file" }],
			readText: async () => null,
		}),
		/could not be read/,
	);
	await assert.rejects(
		probeRepoShape({
			listRoot: async () => ({ type: "file" }),
			readText: async () => null,
		}),
		/not a directory listing/,
	);
	const listingError = errorWith(new Error("forbidden"), "status", 403);
	await assert.rejects(
		probeRepoShape({
			listRoot: async () => {
				throw listingError;
			},
			readText: async () => null,
		}),
		(e) => e === listingError,
	);
	console.log(
		"ok: probeRepoShape — files only, pyproject.toml read when listed, unreadable root or pyproject throws",
	);

	// This repository runs its own rendering: .github/dependabot.yml is the
	// render for this checkout's root, byte for byte.
	assert.strictEqual(
		fs.readFileSync(".github/dependabot.yml", "utf8"),
		renderDependabot({ fs, shape: shapeOfDirectory({ fs, path, dir: root }) }),
		".github/dependabot.yml is not the render for this repository; run `node ops/render-dependabot.js > .github/dependabot.yml`",
	);
	// The seed payload carries exactly the renderer's bytes for the shape it is given.
	const uv = shapeFromRoot({ names: ["uv.lock"] });
	assert.strictEqual(reexported, renderDependabot);
	assert.strictEqual(
		buildSeedPayload({ fs, categories: ["dependabot"], repoShape: uv })[
			".github/dependabot.yml"
		],
		renderDependabot({ fs, shape: uv }),
	);
	console.log(
		"ok: self-config — .github/dependabot.yml is this repository's own render; the seed payload carries the render",
	);

	const nestedPinned = shapeFromRoot({
		names: ["requirements-ci.txt", ".pre-commit-config.yaml"],
		nestedPackages: [
			{
				directory: "constellation-gate",
				hashPinned: true,
				requirements: [],
				pep621: true,
			},
		],
	});
	const nestedPinnedYml = renderDependabot({ fs, shape: nestedPinned });
	assert.match(nestedPinnedYml, /package-ecosystem: pip/);
	assert.match(nestedPinnedYml, /directory: "\/"/);
	assert.doesNotMatch(nestedPinnedYml, /directory: "\/constellation-gate"/);
	const nestedOpen = shapeFromRoot({
		names: ["requirements-ci.txt"],
		nestedPackages: [
			{
				directory: "constellation-gate",
				hashPinned: false,
				requirements: [],
				pep621: true,
			},
		],
	});
	const nestedOpenYml = renderDependabot({ fs, shape: nestedOpen });
	assert.match(nestedOpenYml, /directory: "\/constellation-gate"/);
	const nestedOnly = shapeFromRoot({
		names: [],
		nestedPackages: [
			{
				directory: "constellation-gate",
				hashPinned: false,
				requirements: [],
				pep621: true,
			},
		],
	});
	const nestedOnlyYml = renderDependabot({ fs, shape: nestedOnly });
	assert.match(nestedOnlyYml, /directory: "\/constellation-gate"/);
	assert.doesNotMatch(
		nestedOnlyYml.split('directory: "/constellation-gate"')[0],
		/package-ecosystem: pip[\s\S]*directory: "\/"/,
	);
	console.log(
		"ok: nested Python package is not pointed at / merely because the root has requirements, and hash-pinned nested locks omit automatic pip updates",
	);

	// A checkout of another repository in the tree is not a nested package of
	// this one: neither a declared external checkout (CI fetches the semantic
	// compiler into l9-semantic-compiler-engine/) nor any directory that is its
	// own git checkout. Only the repository's own directories count.
	const os = require("node:os");
	const tree = fs.mkdtempSync(path.join(os.tmpdir(), "render-external-"));
	try {
		fs.mkdirSync(path.join(tree, ".l9"));
		fs.writeFileSync(
			path.join(tree, ".l9", "external-checkout.json"),
			JSON.stringify({ repository: "Quantum-L9/other", path: "external-repo" }),
		);
		for (const dir of ["external-repo", "cloned", "own-package"]) {
			fs.mkdirSync(path.join(tree, dir));
			fs.writeFileSync(path.join(tree, dir, "requirements.txt"), "requests\n");
		}
		fs.mkdirSync(path.join(tree, "cloned", ".git"));
		const treeShape = shapeOfDirectory({ fs, path, dir: tree });
		assert.deepStrictEqual(
			treeShape.nestedPackages.map((pkg) => pkg.directory),
			["own-package"],
			"external and nested git checkouts must not be rendered as this repository's packages",
		);
	} finally {
		fs.rmSync(tree, { recursive: true, force: true });
	}
	console.log(
		"ok: declared external checkouts and nested git checkouts are not this repository's packages",
	);

	// F-411-4: a nested directory name is a quoted YAML scalar, never raw
	// text. A `"` cannot close the scalar and a quote+newline cannot inject a
	// mapping entry; a name with no safe printable form fails the render.
	{
		// Parsed by PyYAML (as ops/test-render-coderabbit.js does): python3 from
		// PATH, isolated (-I), no network.
		const yamlLoad = (text) => {
			const res = require("node:child_process").spawnSync(
				"python3",
				[
					"-I",
					"-c",
					"import sys, json, yaml; json.dump(yaml.safe_load(sys.stdin.read()), sys.stdout)",
				],
				{ encoding: "utf8", input: text },
			); // NOSONAR S4036: runner PATH by design
			assert.strictEqual(
				res.status,
				0,
				`python3 yaml parse failed: ${res.stderr}`,
			);
			return JSON.parse(res.stdout);
		};
		const nestedAt = (directory) =>
			shapeFromRoot({
				names: [],
				nestedPackages: [
					{ directory, hashPinned: false, requirements: ["requirements.txt"] },
				],
			});
		for (const directory of ['we"ird', "back\\slash", "sp ace: #x", "it's"]) {
			const out = renderDependabot({ fs, shape: nestedAt(directory) });
			const doc = yamlLoad(out);
			const pip = doc.updates.filter((u) => u["package-ecosystem"] === "pip");
			assert.deepStrictEqual(
				pip.map((u) => u.directory),
				[`/${directory}`],
				`hostile directory ${JSON.stringify(directory)} must round-trip as one pip entry`,
			);
		}
		for (const directory of [
			'x"\n  - package-ecosystem: npm\n    directory: "/',
			"line\nbreak",
			"tab\there",
			"sep\u2028arator",
		]) {
			assert.throws(
				() => nestedAt(directory),
				/cannot be rendered safely/,
				`directory ${JSON.stringify(directory)} must fail closed`,
			);
		}
	}
	console.log(
		"ok: nested directory names are emitted as quoted YAML scalars; a name with control characters fails closed",
	);

	// A nested pyproject.toml without a PEP 621 [project] table (tool config
	// only) is not a package, exactly as at the root; one with [project] is.
	{
		const tree = fs.mkdtempSync(
			path.join(require("node:os").tmpdir(), "render-nested-pep621-"),
		);
		try {
			fs.mkdirSync(path.join(tree, "tools-only"));
			fs.writeFileSync(
				path.join(tree, "tools-only", "pyproject.toml"),
				"[tool.ruff]\nline-length = 100\n",
			);
			fs.mkdirSync(path.join(tree, "real-pkg"));
			fs.writeFileSync(
				path.join(tree, "real-pkg", "pyproject.toml"),
				'[project]\nname = "real"\n',
			);
			const local = shapeOfDirectory({ fs, path, dir: tree });
			assert.deepStrictEqual(
				local.nestedPackages.map((p) => p.directory),
				["real-pkg"],
				"a tool-config-only nested pyproject.toml is not a pip package",
			);
			const files = {
				"tools-only/pyproject.toml": "[tool.ruff]\nline-length = 100\n",
				"real-pkg/pyproject.toml": '[project]\nname = "real"\n',
			};
			const remote = await probeRepoShape({
				listRoot: async () => [
					{ name: "tools-only", type: "dir" },
					{ name: "real-pkg", type: "dir" },
				],
				listDir: async () => [{ name: "pyproject.toml", type: "file" }],
				readText: async (p) => (p in files ? files[p] : null),
			});
			assert.deepStrictEqual(
				remote.nestedPackages.map((p) => p.directory),
				["real-pkg"],
				"the API probe applies the same PEP 621 rule",
			);
		} finally {
			fs.rmSync(tree, { recursive: true, force: true });
		}
	}
	console.log(
		"ok: a nested pyproject.toml without [project] is not rendered as a pip package (local and API probes agree)",
	);

	// MC-A499: Constellation.Gate's hash-pinned constellation-gate/ still gets a
	// pip entry; the hash-pinned rule is unchanged for every other repository.
	const GATE = "Quantum-L9/Constellation.Gate";
	assert.strictEqual(hashPinnedOverride(GATE, "constellation-gate"), true);
	assert.strictEqual(
		hashPinnedOverride("quantum-l9/constellation.gate", "constellation-gate"),
		true,
		"owner/name matches case-insensitively",
	);
	assert.strictEqual(hashPinnedOverride(GATE, "src"), false);
	assert.strictEqual(
		hashPinnedOverride("Quantum-L9/l9-state", "constellation-gate"),
		false,
	);
	assert.throws(() => hashPinnedOverride(null, "x"), TypeError);
	assert.throws(
		() => renderDependabot({ fs, shape: nestedPinned, repository: null }),
		TypeError,
	);
	for (const key of Object.keys(HASH_PINNED_PIP_OVERRIDES)) {
		assert.strictEqual(key, key.toLowerCase(), `${key}: key is lower case`);
	}

	// Gate's real shape: root requirements-ci.txt + .pre-commit-config.yaml and a
	// hash-pinned PEP 621 package in constellation-gate/ (nestedPinned above).
	const gate = renderDependabot({
		fs,
		shape: nestedPinned,
		repository: GATE,
	});
	assert.strictEqual(
		gate,
		renderDependabot({ fs, shape: nestedPinned, repository: GATE }),
	);
	const gateBlocks = gate.split(/\n(?= {2}- package-ecosystem: )/).slice(1);
	assert.deepStrictEqual(
		gateBlocks.map((b) => [
			b.match(/^ {2}- package-ecosystem: (\S+)/)[1],
			b.match(/^ {4}directory: (.+)$/m)[1],
		]),
		[
			["github-actions", '"/"'],
			["pip", '"/"'],
			["pip", '"/constellation-gate"'],
			["pre-commit", '"/"'],
		],
		"Gate renders the root pip entry and a constellation-gate/ pip entry",
	);
	const nestedGateIgnores = [
		...gateBlocks[2].matchAll(/^ {6}- dependency-name: "([^"]+)"$/gm),
	]
		.map((m) => m[1])
		.filter((n) => n !== "*");
	assert.deepStrictEqual(nestedGateIgnores, owned.pip);
	assert.match(gateBlocks[2], MAJOR_RULE, "nested Gate entry is safe-only");
	// Root pip, then the nested pip entry (renderedEcosystems lists each entry).
	assert.deepStrictEqual(renderedEcosystems(nestedPinned, GATE), [
		"github-actions",
		"pip",
		"pip",
		"pre-commit",
	]);
	assert.deepStrictEqual(renderedEcosystems(nestedPinned), [
		"github-actions",
		"pip",
		"pre-commit",
	]);
	// The same shape for any other repository is exactly today's render.
	for (const repository of ["", "Quantum-L9/l9-state", "Quantum-L9/gate_sdk"]) {
		assert.strictEqual(
			renderDependabot({ fs, shape: nestedPinned, repository }),
			nestedPinnedYml,
			`${repository || "(no repository)"}: hash-pinned rule unchanged`,
		);
	}
	// No churn: every fixture renders byte-identically for any repository.
	for (const name of fixtures) {
		const spec = JSON.parse(
			fs.readFileSync(`${FIXTURES}/${name}/root.json`, "utf8"),
		);
		const shape = shapeFromRoot({
			names: spec.names,
			pyprojectText: spec.pyproject ?? null,
		});
		const golden = fs.readFileSync(`${FIXTURES}/${name}/expected.yml`, "utf8");
		for (const repository of ["", GATE, "Quantum-L9/l9-ci-core"]) {
			assert.strictEqual(
				renderDependabot({ fs, shape, repository }),
				golden,
				`${name} as ${repository || "(no repository)"}: no churn`,
			);
		}
	}
	// The seed payload carries the override for Gate only.
	assert.strictEqual(
		buildSeedPayload({
			fs,
			categories: ["dependabot"],
			repository: GATE,
			repoShape: nestedPinned,
		})[".github/dependabot.yml"],
		gate,
	);
	assert.strictEqual(
		buildSeedPayload({
			fs,
			categories: ["dependabot"],
			repository: "Quantum-L9/l9-state",
			repoShape: nestedPinned,
		})[".github/dependabot.yml"],
		nestedPinnedYml,
	);
	console.log(
		"ok: hash-pinned override — Gate's constellation-gate/ gets pip; every other repository and fixture renders as before",
	);

	console.log("\nall dependabot render scenarios passed");
})()
	.catch((e) => {
		console.error(e);
		process.exitCode = 1;
	})
	.finally(() => process.chdir(origCwd));
