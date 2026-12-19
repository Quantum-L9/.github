"use strict";

const crypto = require("node:crypto");

/**
 * Render a consumer's `.github/dependabot.yml` from this repository's
 * fragments, the consumer's root shape, and the vendored Core list of
 * Core-owned tools. ADR: docs/adr/0019-dependabot-managed-rendered.md.
 *
 * Pure: `fs` is injected (as in buildSeedPayload) and every path is
 * repository-relative, so the seeders, continuous-sync and the local CLI all
 * compare against and write the same bytes for the same shape.
 *
 * The shape is never guessed. A missing or malformed shape throws instead of
 * falling back to the github-actions-only render, which would wipe a
 * consumer's legitimate uv / pip / pre-commit entries on the next restore.
 */

const FRAGMENT_DIR = "policies/dependabot";
const SOURCE_RECORD = `${FRAGMENT_DIR}/core-owned-tools.source.json`;
const CORE_OWNED_SCHEMA = "l9.core-owned-tools/v1";
const IGNORE_TOKEN = "{{ignore}}";
// Safe-only (ADR-0019 revision 2026-11-11): no ecosystem proposes a semver-major
// bump. Dependabot applies `ignore` to version and security updates alike, so a
// fix published only in a new major surfaces as a Dependabot alert, not a PR.
// base-actions.yml.tpl carries the same two lines literally.
const MAJOR_IGNORE = Object.freeze([
	'      - dependency-name: "*"',
	'        update-types: ["version-update:semver-major"]',
]);

// Root files that decide the rendered ecosystems. Nested Python packages are
// probed one directory down by the same rule as the root (a requirements*.txt,
// or a pyproject.toml with a PEP 621 `[project]` table; a tool-config-only
// pyproject.toml is not a package). A nested package with hash-pinned locks is
// not given automatic pip updates, and is not pointed at `/` merely because the
// root has requirements*.txt. ADR 0019, revision 2026-12-16.
const UV_LOCK = "uv.lock";
const PYPROJECT = "pyproject.toml";
const PRE_COMMIT_CONFIG = ".pre-commit-config.yaml";
const PACKAGE_JSON = "package.json";
const REQUIREMENTS_RE = /^requirements.*\.txt$/;
const PEP621_RE = /^\[project\]\s*$/m;
// A nested directory name is emitted as a YAML double-quoted scalar. Control
// characters, line/paragraph separators and the BOM have no safe printable
// form there (YAML 1.1 readers break lines on U+2028/U+2029), so a directory
// carrying one fails the render closed rather than being guessed at.
function unsafeDirectoryName(name) {
	for (const ch of name) {
		const cp = ch.codePointAt(0);
		if (
			cp <= 0x1f ||
			(cp >= 0x7f && cp <= 0x9f) ||
			cp === 0x2028 ||
			cp === 0x2029 ||
			cp === 0xfeff
		)
			return true;
	}
	return false;
}

const SHAPE_BOOLEANS = Object.freeze(["uvLock", "pep621", "preCommit", "npm"]);

// Hash-pinned nested packages that still get a pip entry (MC-A499). The rule
// above stands for every other repository. Listed here, reviewed, by exact
// owner/name (compared case-insensitively, as GitHub does) and nested directory.
// Dependabot's pip ecosystem then updates the package's PEP 621 pyproject.toml
// and *.txt files; it does not regenerate hash-pinned *.lock files, which stay
// the repository's own lock refresh.
const HASH_PINNED_PIP_OVERRIDES = Object.freeze({
	// Constellation.Gate: the package, its pyproject.toml and its locks live in
	// constellation-gate/; the root carries only requirements-ci.txt.
	"quantum-l9/constellation.gate": Object.freeze(["constellation-gate"]),
});

/** Whether a hash-pinned nested package of `repository` still gets pip. */
function hashPinnedOverride(repository, directory) {
	if (typeof repository !== "string") {
		throw new TypeError("repository must be an owner/name string");
	}
	const dirs = HASH_PINNED_PIP_OVERRIDES[repository.toLowerCase()] || [];
	return dirs.includes(directory);
}

/** A nested package renders pip unless it is hash-pinned and not overridden. */
function nestedRendersPip(pkg, repository) {
	if (!(pkg.requirements.length || pkg.pep621)) return false;
	return !pkg.hashPinned || hashPinnedOverride(repository, pkg.directory);
}

// Code-unit order, not locale order: the render must be byte-identical on
// every runner, whatever its locale.
const byCodeUnit = (a, b) => {
	if (a < b) return -1;
	return a > b ? 1 : 0;
};

function readRequired(fs, path) {
	try {
		return fs.readFileSync(path);
	} catch (err) {
		throw new Error(
			`seed source ${path} is missing or not a file (${err.code || err.message}) — refusing to render dependabot.yml`,
		);
	}
}

/**
 * Derive the shape from the names of the files at a repository root.
 * @param {object} o
 * @param {string[]} o.names  root file names (directories excluded)
 * @param {string|null} [o.pyprojectText]  required when names lists pyproject.toml
 * @returns {{uvLock: boolean, requirements: string[], pep621: boolean, preCommit: boolean, npm: boolean}}
 */
function shapeFromRoot({
	names,
	pyprojectText = null,
	nestedPackages = [],
} = {}) {
	if (!Array.isArray(names) || names.some((n) => typeof n !== "string")) {
		throw new TypeError(
			"shapeFromRoot requires names: string[] (the repository root file names)",
		);
	}
	const hasPyproject = names.includes(PYPROJECT);
	if (hasPyproject && typeof pyprojectText !== "string") {
		throw new Error(
			`${PYPROJECT} is listed at the root but its text was not read`,
		);
	}
	const nested = Array.isArray(nestedPackages)
		? nestedPackages
				.filter(
					(pkg) =>
						pkg &&
						typeof pkg.directory === "string" &&
						pkg.directory.length > 0 &&
						pkg.directory !== "/",
				)
				.map((pkg) => {
					const directory = pkg.directory.replace(/^\/+|\/+$/g, "");
					if (!directory || unsafeDirectoryName(directory)) {
						throw new TypeError(
							`nested package directory ${JSON.stringify(pkg.directory)} cannot be rendered safely`,
						);
					}
					return Object.freeze({
						directory,
						hashPinned: pkg.hashPinned === true,
						requirements: Object.freeze(
							Array.isArray(pkg.requirements)
								? pkg.requirements.filter((n) => typeof n === "string")
								: [],
						),
						pep621: pkg.pep621 === true,
					});
				})
				.sort((a, b) => byCodeUnit(a.directory, b.directory))
		: [];
	return Object.freeze({
		uvLock: names.includes(UV_LOCK),
		requirements: Object.freeze(
			[...new Set(names.filter((n) => REQUIREMENTS_RE.test(n)))].sort(
				byCodeUnit,
			),
		),
		pep621: hasPyproject && PEP621_RE.test(pyprojectText),
		preCommit: names.includes(PRE_COMMIT_CONFIG),
		// Dependabot's npm ecosystem covers npm, yarn and pnpm: a root package.json
		// is the manifest it reads. Without this a restore would delete the npm
		// entry of every Node repository (ADR 0019).
		npm: names.includes(PACKAGE_JSON),
		nestedPackages: Object.freeze(nested),
	});
}

/**
 * Probe a repository root through caller-supplied readers and derive its shape.
 * Shared by every remote entrypoint so none renders on its own.
 * @param {object} o
 * @param {() => Promise<{name: string, type: string}[]>} o.listRoot
 *   the root listing; must throw on anything but a readable directory
 * @param {(path: string) => Promise<string|null>} o.readText
 *   a root file's text; null only when the file is absent (404)
 */
async function probeRepoShape({ listRoot, readText, listDir } = {}) {
	const entries = await listRoot();
	if (!Array.isArray(entries)) {
		throw new Error("repository root listing is not a directory listing");
	}
	const names = entries.filter((e) => e?.type === "file").map((e) => e.name);
	let pyprojectText = null;
	if (names.includes(PYPROJECT)) {
		pyprojectText = await readText(PYPROJECT);
		if (typeof pyprojectText !== "string") {
			throw new Error(
				`${PYPROJECT} is listed at the root but could not be read`,
			);
		}
	}
	const nestedPackages = [];
	if (typeof listDir === "function") {
		for (const entry of entries.filter((e) => e?.type === "dir")) {
			if (!entry.name || entry.name.startsWith(".")) continue;
			let childEntries;
			try {
				childEntries = await listDir(entry.name);
			} catch (err) {
				if (err && err.status === 404) continue;
				throw err;
			}
			if (!Array.isArray(childEntries)) continue;
			const childNames = childEntries
				.filter((e) => e?.type === "file")
				.map((e) => e.name);
			const requirements = childNames
				.filter((n) => REQUIREMENTS_RE.test(n))
				.sort(byCodeUnit);
			let childPyproject = null;
			if (childNames.includes(PYPROJECT)) {
				childPyproject = await readText(`${entry.name}/${PYPROJECT}`);
			}
			const pep621 =
				childNames.includes(PYPROJECT) &&
				typeof childPyproject === "string" &&
				PEP621_RE.test(childPyproject);
			if (!requirements.length && !pep621) continue;
			const hashPinned = childNames.some(
				(n) => /\.lock$/.test(n) || n === UV_LOCK,
			);
			nestedPackages.push({
				directory: entry.name,
				hashPinned,
				requirements,
				pep621,
			});
		}
	}
	return shapeFromRoot({ names, pyprojectText, nestedPackages });
}

function assertShape(shape) {
	if (!shape || typeof shape !== "object") {
		throw new TypeError(
			"renderDependabot requires a repository shape (ops/render-dependabot.js shapeFromRoot); refusing to render without one",
		);
	}
	for (const key of SHAPE_BOOLEANS) {
		if (typeof shape[key] !== "boolean") {
			throw new TypeError(
				`repository shape.${key} must be a boolean (got ${typeof shape[key]})`,
			);
		}
	}
	if (
		!Array.isArray(shape.requirements) ||
		shape.requirements.some((n) => typeof n !== "string")
	) {
		throw new TypeError("repository shape.requirements must be a string[]");
	}
	if (
		shape.nestedPackages !== undefined &&
		!Array.isArray(shape.nestedPackages)
	) {
		throw new TypeError("repository shape.nestedPackages must be an array");
	}
}

/**
 * Read the vendored Core list, verify its bytes against the recorded digest,
 * and return the Core-owned dependency names per Dependabot ecosystem.
 * Names come from `tools[].ecosystems` verbatim; there is no alias table.
 * `non_dependency_lock_keys` (pip, python) are not dependency names.
 * @returns {Record<string, string[]>} ecosystem -> sorted, de-duplicated names
 */
function loadCoreOwnedNames(fs) {
	const record = JSON.parse(readRequired(fs, SOURCE_RECORD).toString("utf8"));
	for (const key of ["repository", "path", "commit", "sha256", "vendored_at"]) {
		if (typeof record[key] !== "string" || !record[key]) {
			throw new Error(`${SOURCE_RECORD} is missing ${key}`);
		}
	}
	if (!/^[0-9a-f]{40}$/.test(record.commit))
		throw new Error(`${SOURCE_RECORD} commit is not a full sha`);
	const bytes = readRequired(fs, record.vendored_at);
	const digest = crypto.createHash("sha256").update(bytes).digest("hex");
	if (digest !== record.sha256) {
		throw new Error(
			`${record.vendored_at} sha256 ${digest} does not match ${SOURCE_RECORD} (${record.sha256}); ` +
				"the vendored Core bytes, commit and digest move together",
		);
	}
	const list = JSON.parse(bytes.toString("utf8"));
	if (list.schema !== CORE_OWNED_SCHEMA || !Array.isArray(list.tools)) {
		throw new Error(`${record.vendored_at} is not ${CORE_OWNED_SCHEMA}`);
	}
	const byEcosystem = {};
	for (const tool of list.tools) {
		for (const [ecosystem, names] of Object.entries(tool.ecosystems || {})) {
			if (
				!Array.isArray(names) ||
				names.some((n) => typeof n !== "string" || !n)
			) {
				throw new Error(
					`${record.vendored_at}: tool ${tool.name} ecosystem ${ecosystem} names must be non-empty strings`,
				);
			}
			byEcosystem[ecosystem] = [...(byEcosystem[ecosystem] || []), ...names];
		}
	}
	for (const ecosystem of Object.keys(byEcosystem)) {
		byEcosystem[ecosystem] = [...new Set(byEcosystem[ecosystem])].sort(
			byCodeUnit,
		);
	}
	return byEcosystem;
}

function fragment(fs, name, ignoreNames = []) {
	const text = readRequired(fs, `${FRAGMENT_DIR}/${name}.yml.tpl`)
		.toString("utf8")
		.replaceAll("\r\n", "\n");
	const lines = text.split("\n");
	while (lines.length && lines.at(-1) === "") lines.pop();
	const tokens = lines.filter((l) => l.includes(IGNORE_TOKEN));
	if (tokens.length > 1)
		throw new Error(`fragment ${name} carries more than one ${IGNORE_TOKEN}`);
	if (!tokens.length) return lines;
	if (tokens[0].trim() !== IGNORE_TOKEN)
		throw new Error(
			`fragment ${name}: ${IGNORE_TOKEN} must stand alone on its line`,
		);
	// Every ecosystem ends its ignore list with MAJOR_IGNORE, so the block is
	// never empty even when Core owns nothing in that ecosystem.
	const block = [
		"    ignore:",
		...ignoreNames.map((n) => `      - dependency-name: ${JSON.stringify(n)}`),
		...MAJOR_IGNORE,
	];
	return lines.flatMap((l) => (l === tokens[0] ? block : [l]));
}

/**
 * @param {object} o
 * @param {typeof import('fs')} o.fs
 * @param {ReturnType<typeof shapeFromRoot>} o.shape
 * @param {string} [o.repository]  owner/name; selects HASH_PINNED_PIP_OVERRIDES
 * @returns {string} dependabot.yml bytes: LF, exactly one trailing newline
 */
function renderDependabot({ fs, shape, repository = "" } = {}) {
	if (!fs) throw new Error("renderDependabot requires fs");
	assertShape(shape);
	hashPinnedOverride(repository, "");
	const owned = loadCoreOwnedNames(fs);
	const lines = [...fragment(fs, "header"), ...fragment(fs, "base-actions")];
	if (shape.uvLock) {
		lines.push(...fragment(fs, "uv", owned.uv || []));
	} else if (shape.requirements.length || shape.pep621) {
		lines.push(...fragment(fs, "pip", owned.pip || []));
	}
	const nested = Array.isArray(shape.nestedPackages)
		? shape.nestedPackages
		: [];
	if (!shape.uvLock) {
		for (const pkg of nested) {
			if (!nestedRendersPip(pkg, repository)) continue;
			lines.push(
				...fragment(fs, "pip", owned.pip || []).map((line) =>
					line === '    directory: "/"'
						? // JSON string syntax is a valid YAML double-quoted scalar:
							// `"` and backslash are escaped, so a name cannot close the
							// scalar or start a new mapping entry.
							`    directory: ${JSON.stringify(`/${pkg.directory}`)}`
						: line,
				),
			);
		}
	}
	if (shape.npm) lines.push(...fragment(fs, "npm", owned.npm || []));
	if (shape.preCommit)
		lines.push(...fragment(fs, "pre-commit", owned["pre-commit"] || []));
	return `${lines.join("\n")}\n`;
}

/** The ecosystems a shape renders, in render order. */
function renderedEcosystems(shape, repository = "") {
	assertShape(shape);
	hashPinnedOverride(repository, "");
	const out = ["github-actions"];
	if (shape.uvLock) out.push("uv");
	else if (shape.requirements.length || shape.pep621) out.push("pip");
	const nested = Array.isArray(shape.nestedPackages)
		? shape.nestedPackages
		: [];
	if (
		!shape.uvLock &&
		nested.some((pkg) => nestedRendersPip(pkg, repository))
	) {
		out.push("pip");
	}
	if (shape.npm) out.push("npm");
	if (shape.preCommit) out.push("pre-commit");
	return out;
}

/**
 * Top-level directory names declared as external checkouts in
 * `.l9/external-checkout.json` (one object, or an array of them, each with a
 * repository-relative `path`). An unreadable or malformed file declares none.
 */
function externalCheckoutPaths({ fs, path, dir }) {
	const found = new Set();
	const file = path.join(dir, ".l9", "external-checkout.json");
	if (!fs.existsSync(file)) return found;
	let declared;
	try {
		declared = JSON.parse(fs.readFileSync(file, "utf8"));
	} catch {
		return found;
	}
	for (const item of Array.isArray(declared) ? declared : [declared]) {
		const rel = item && typeof item.path === "string" ? item.path : "";
		const top = rel.replace(/^\.?\/+/, "").split("/")[0];
		if (top) found.add(top);
	}
	return found;
}

/** Shape of a local checkout: its root files, plus pyproject.toml when present. */
function shapeOfDirectory({ fs, path, dir }) {
	const names = fs
		.readdirSync(dir, { withFileTypes: true })
		.filter((d) => d.isFile())
		.map((d) => d.name);
	const pyprojectText = names.includes(PYPROJECT)
		? fs.readFileSync(path.join(dir, PYPROJECT), "utf8")
		: null;
	// Only this repository's own directories are packages. A checkout of another
	// repository placed in the tree (a declared external checkout such as the
	// semantic compiler CI fetches, or any directory that is its own git
	// checkout) is not part of this repository: the API-backed probe never sees
	// it, so counting it here would make the local render disagree with the
	// seeded one.
	const external = externalCheckoutPaths({ fs, path, dir });
	const nestedPackages = [];
	for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
		if (!entry.isDirectory() || entry.name.startsWith(".")) continue;
		if (external.has(entry.name)) continue;
		const child = path.join(dir, entry.name);
		if (fs.existsSync(path.join(child, ".git"))) continue;
		let childNames = [];
		try {
			childNames = fs
				.readdirSync(child, { withFileTypes: true })
				.filter((d) => d.isFile())
				.map((d) => d.name);
		} catch {
			continue;
		}
		const childPyproject = childNames.includes(PYPROJECT)
			? fs.readFileSync(path.join(child, PYPROJECT), "utf8")
			: null;
		const requirements = childNames
			.filter((n) => REQUIREMENTS_RE.test(n))
			.sort(byCodeUnit);
		const pep621 =
			childNames.includes(PYPROJECT) &&
			typeof childPyproject === "string" &&
			PEP621_RE.test(childPyproject);
		if (!requirements.length && !pep621) continue;
		const hashPinned = childNames.some(
			(n) => /\.lock$/.test(n) || n === UV_LOCK,
		);
		nestedPackages.push({
			directory: entry.name,
			hashPinned,
			requirements,
			pep621,
		});
	}
	return shapeFromRoot({ names, pyprojectText, nestedPackages });
}

/**
 * CLI: `node ops/render-dependabot.js [--root <dir>] [--repository <owner/name>]`
 * prints the render for <dir> (default: this repository, whose own
 * .github/dependabot.yml is it); --repository selects HASH_PINNED_PIP_OVERRIDES.
 */
if (require.main === module) {
	const fs = require("node:fs");
	const path = require("node:path");
	const args = process.argv.slice(2);
	const at = args.indexOf("--root");
	const dir = path.resolve(
		at === -1 ? path.resolve(__dirname, "..") : args[at + 1] || "",
	);
	const repoAt = args.indexOf("--repository");
	const repository = repoAt === -1 ? "" : args[repoAt + 1] || "";
	try {
		const shape = shapeOfDirectory({ fs, path, dir });
		process.chdir(path.resolve(__dirname, ".."));
		process.stdout.write(renderDependabot({ fs, shape, repository }));
	} catch (err) {
		console.error(`❌ ERROR: ${err.message}`);
		process.exit(2);
	}
}

module.exports = {
	FRAGMENT_DIR,
	SOURCE_RECORD,
	CORE_OWNED_SCHEMA,
	HASH_PINNED_PIP_OVERRIDES,
	hashPinnedOverride,
	shapeFromRoot,
	shapeOfDirectory,
	probeRepoShape,
	loadCoreOwnedNames,
	renderDependabot,
	renderedEcosystems,
};
