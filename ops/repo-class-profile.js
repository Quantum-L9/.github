"use strict";

/**
 * Resolve the organization birth profile for a repository class.
 *
 * The organization does not seed "every file into every repository". It applies
 * every capability that is *applicable* to that repository's class. This module
 * is the resolver for `policies/repo-classes.yml`, shared by:
 *
 *   - ops/build-seed-payload.js        (payload filtering)
 *   - .github/workflows/auto-seed-new-repo.yml
 *   - .github/workflows/repo-birth-bootstrap.yml
 *   - .github/workflows/enforce-policies.yml / preflight-scheduled.yml
 *     (mandatory-file waivers; read-only coverage for the preflight)
 *   - Quantum-L9/l9-repo-template scripts/birth-runner/new_repo.py (via the
 *     same JSON-in-YAML file, read with json.loads)
 *
 * Why this exists: `l9-repo-template` fails closed on repo-local organization
 * CI distribution (scripts/inventory_check.py DENY_CI_DISTRIBUTION). Seeding
 * the historic default categories into a template-born repository writes
 * `.github/workflows/governance.yml`, `l9-analysis.yml`, `l9-lint-test.yml`
 * and `.github/governance/*` — every one of which makes `make verify` fail in
 * the newborn. Automating that seed without a class contract would only
 * automate the contradiction faster.
 */

const DEFAULT_CLASSES_PATH = "policies/repo-classes.yml";
const MODES = Object.freeze(["inherit", "materialize", "remote_apply"]);

/**
 * Parse the JSON-in-YAML class file.
 *
 * Full-line `#` comments are stripped before JSON.parse so the policy file can
 * document itself. Only lines whose first non-space character is `#` are
 * removed, so a `#` inside a JSON string value is preserved. A JSON string must
 * therefore never be the first thing on a line after a `#`; the policy file is
 * validated by ops/test-repo-class-profile.js.
 *
 * @param {string} text
 * @returns {object}
 */
function parseJsonInYaml(text) {
	if (typeof text !== "string" || !text.trim()) {
		throw new Error("repo-classes policy is empty");
	}
	const stripped = text.replace(/^[ \t]*#.*$/gm, "");
	try {
		return JSON.parse(stripped);
	} catch (err) {
		throw new Error(`repo-classes policy is not JSON-in-YAML: ${err.message}`);
	}
}

/**
 * @param {typeof import('fs')} fs
 * @param {string} [path]
 * @returns {object} the parsed policy document
 */
function loadRepoClasses(fs, path = DEFAULT_CLASSES_PATH) {
	if (!fs) throw new Error("loadRepoClasses requires fs");
	if (!fs.existsSync(path))
		throw new Error(`repo-classes policy not found: ${path}`);
	const doc = parseJsonInYaml(fs.readFileSync(path, "utf8"));
	if (
		!doc ||
		typeof doc !== "object" ||
		!doc.classes ||
		typeof doc.classes !== "object"
	) {
		throw new Error(`${path} has no classes map`);
	}
	if (!doc.classes[doc.default_class]) {
		throw new Error(
			`${path} default_class ${doc.default_class} is not defined`,
		);
	}
	for (const [repo, cls] of Object.entries(doc.overrides || {})) {
		if (!doc.classes[cls]) {
			throw new Error(`${path} override ${repo} names undefined class ${cls}`);
		}
	}
	validateDistributionPolicy(doc, path);
	return doc;
}

const REALIZATIONS = Object.freeze(["managed", "missing_only"]);
const TRANSFORMS = Object.freeze(["advisory_url"]);
const RENDERS = Object.freeze(["dependabot", "coderabbit"]);
const RESOLUTION_STEPS = Object.freeze([
	"marker",
	"operator_override",
	"overrides",
	"default_class",
]);

const isMap = (v) => v !== null && typeof v === "object" && !Array.isArray(v);

/**
 * One destination of a seed category: exactly one owner of its bytes, a known
 * realization, and a known transform when one is named.
 * @param {(msg: string) => never} fail
 * @param {string} cat
 * @param {object} d
 */
function validateDestination(fail, cat, d) {
	if (typeof d?.dest !== "string" || !d.dest) {
		fail(`seed category ${cat} has a destination without dest`);
	}
	const owners = ["source", "render"].filter((k) => d[k] !== undefined);
	if (owners.length !== 1) {
		fail(`${cat} ${d.dest} must name exactly one of source or render`);
	}
	if (d.source !== undefined && (typeof d.source !== "string" || !d.source)) {
		fail(`${cat} ${d.dest} has an unreadable source`);
	}
	if (d.render !== undefined && !RENDERS.includes(d.render)) {
		fail(`${cat} ${d.dest} names unknown render ${d.render}`);
	}
	if (!REALIZATIONS.includes(d.realization)) {
		fail(`${cat} ${d.dest} has unknown realization ${d.realization}`);
	}
	if (d.transform !== undefined && !TRANSFORMS.includes(d.transform)) {
		fail(`${cat} ${d.dest} names unknown transform ${d.transform}`);
	}
}

/**
 * The seed-category catalog: every category has destinations, none is also
 * retired, no destination is written by two categories, and every class names
 * only defined categories.
 * @param {(msg: string) => never} fail
 * @param {object} doc
 */
function validateSeedCategories(fail, doc) {
	const cats = doc.seed_categories;
	if (!isMap(cats)) fail("has no seed_categories map");
	const retired = doc.retired_seed_categories;
	if (!isMap(retired)) fail("has no retired_seed_categories map");
	const writer = new Map();
	for (const [cat, def] of Object.entries(cats)) {
		if (Object.hasOwn(retired, cat)) {
			fail(`seed category ${cat} is both active and retired`);
		}
		const dests = def?.destinations;
		if (!Array.isArray(dests) || dests.length === 0) {
			fail(`seed category ${cat} declares no destinations`);
		}
		for (const d of dests) {
			validateDestination(fail, cat, d);
			if (writer.has(d.dest)) {
				fail(`${d.dest} is written by both ${writer.get(d.dest)} and ${cat}`);
			}
			writer.set(d.dest, cat);
		}
	}
	for (const [name, cls] of Object.entries(doc.classes)) {
		const undefinedCat = (cls.seed_categories || []).find(
			(cat) => !Object.hasOwn(cats, cat),
		);
		if (undefinedCat) {
			fail(`class ${name} names undefined seed category ${undefinedCat}`);
		}
	}
}

/**
 * The resolution contract: fixed precedence, no unknown-class default, a
 * marker contract, and an operator override that grants no authority.
 * @param {(msg: string) => never} fail
 * @param {object} res  doc.profile_resolution
 */
function validateResolution(fail, res) {
	if (JSON.stringify(res?.precedence) !== JSON.stringify(RESOLUTION_STEPS)) {
		fail(`profile_resolution.precedence must be ${RESOLUTION_STEPS.join(" > ")}`);
	}
	if (res.unknown_class_defaults !== false) {
		fail("profile_resolution.unknown_class_defaults must be false");
	}
	if (
		typeof res.marker?.schema !== "string" ||
		typeof res.marker?.authority !== "string"
	) {
		fail("profile_resolution.marker must name schema and authority");
	}
	if (res.operator_override?.grants_authority !== false) {
		fail("profile_resolution.operator_override must not grant authority");
	}
}

/**
 * Validate the resolved distribution policy: the seed-category catalog, the
 * resolution contract, the managed opt-out marker and the birth obligations.
 * A policy that fails here would otherwise make the JavaScript the owner of
 * whatever it silently assumed.
 * @param {object} doc
 * @param {string} path  for messages
 */
function validateDistributionPolicy(doc, path) {
	const fail = (msg) => {
		throw new Error(`${path} ${msg}`);
	};
	validateSeedCategories(fail, doc);
	validateResolution(fail, doc.profile_resolution);
	const optOut =
		doc.surfaces?.materialize?.realizations?.managed?.opt_out_marker;
	if (typeof optOut !== "string" || !optOut) {
		fail("surfaces.materialize.realizations.managed names no opt_out_marker");
	}
	const states = doc.birth_obligations?.states;
	if (!Array.isArray(states) || !states.length) {
		fail("birth_obligations declares no states");
	}
}

const MARKER_KEYS = Object.freeze(["schema", "profile", "authority"]);

/**
 * The value of one flat `key: value` marker line: a trailing ` # comment` is
 * dropped, surrounding whitespace and one pair of matching quotes removed.
 * Plain string operations, so no input can make the read backtrack.
 * @param {string} raw  text after the first colon
 * @returns {string}
 */
function markerValue(raw) {
	let v = raw.replace(/\r$/, "");
	const hash = v.search(/\s#/);
	if (hash !== -1) v = v.slice(0, hash);
	v = v.trim();
	const q = v[0];
	if (v.length >= 2 && (q === '"' || q === "'") && v.at(-1) === q) {
		v = v.slice(1, -1);
	}
	return v;
}

/**
 * Plain scalars YAML 1.1 (yaml.safe_load) does not read as strings, as
 * PyYAML's implicit resolvers match them, restricted to the characters a
 * profile value may hold (`[A-Za-z0-9_-]`): null, bool, int and date. A
 * YAML float always holds a `.`, and the timestamp and sexagesimal forms a
 * `:`, so no profile value can be one of those.
 * @type {[string, (v: string) => boolean][]}
 */
const YAML11_TYPED_PLAIN = [
	["null", (v) => ["null", "Null", "NULL"].includes(v)],
	[
		"bool",
		(v) =>
			["yes", "no", "true", "false", "on", "off"].some(
				(w) => v === w || v === w.toUpperCase() || v === w[0].toUpperCase() + w.slice(1),
			),
	],
	[
		"int",
		(v) =>
			[/^-?0b[01_]+$/, /^-?0x[\da-fA-F_]+$/, /^-?0[0-7_]*$/, /^-?[1-9][\d_]*$/].some((re) =>
				re.test(v),
			),
	],
	["date", (v) => /^\d{4}-\d\d-\d\d$/.test(v)],
];

/**
 * The profile value. The value forms are the ones `.github@aa10386` read:
 * blanks around a bare name, nothing else on the line. A trailing comment or
 * any other text refuses; a CRLF line ending, which aa10386's multiline `$`
 * accepted, still reads. Markers fail closed, and no marker refused there
 * may resolve here.
 * The value must also mean the same string to YAML:
 * - Kind 7: quotes must be one matched pair (`"x"` or `'x'`). aa10386 also
 *   read `x'`, which YAML reads as the plain scalar `x'`.
 * - Kind 8: a plain value that YAML 1.1 types (null, bool, int, date)
 *   is not a string to yaml.safe_load, so it refuses.
 *
 * @param {string|undefined} raw text after `profile:`
 * @returns {{value: string|null, refusal: string|null}}
 */
function profileValue(raw) {
	if (typeof raw !== "string") return { value: null, refusal: null };
	const text = raw.replace(/\r$/, "");
	const m = /^[ \t]*(?:"([\w-]+)"|'([\w-]+)'|([\w-]+))[ \t]*$/.exec(text);
	if (!m) {
		const unmatched = /^[ \t]*["']?[\w-]+["']?[ \t]*$/.test(text);
		return {
			value: null,
			refusal: unmatched ? "declares profile with an unmatched quote" : null,
		};
	}
	const plain = m[3];
	const typed = plain && YAML11_TYPED_PLAIN.find(([, is]) => is(plain));
	if (typed) {
		return {
			value: null,
			refusal: `declares profile as a YAML ${typed[0]}, not a string`,
		};
	}
	return { value: m[1] ?? m[2] ?? plain, refusal: null };
}

/**
 * The key of a top-level marker line for the spellings this reader matches
 * to YAML: `profile`, `"profile"`, `'profile'` and `profile ` (blanks before
 * the colon) are one key. Every other key form is refused by
 * unreadableKeyReason, not read here. An indented line belongs to a nested
 * mapping and is not a marker key.
 * `bare` is true only for the unquoted, unpadded spelling.
 *
 * @param {string} raw text before the first `:`
 * @returns {{name: string, bare: boolean}|null}
 */
function markerKey(raw) {
	if (raw.startsWith(" ") || raw.startsWith("\t")) return null;
	let end = raw.length;
	while (end > 0 && (raw[end - 1] === " " || raw[end - 1] === "\t")) end--;
	let name = raw.slice(0, end);
	const q = name[0];
	if (name.length >= 2 && (q === '"' || q === "'") && name.at(-1) === q) {
		name = name.slice(1, -1);
	}
	return { name, bare: name === raw };
}

/**
 * Why a top-level marker line declares a key this reader cannot match to
 * YAML's reading, or null. The reader recognises a key only as plain text or
 * one pair of quotes without escapes, so every other key form fails closed:
 * an explicit `?` key, a tag/anchor/alias (`!`, `&`, `*`) before the key, a
 * double-quoted key containing a `\` escape, and a contract key with no blank
 * after its colon (YAML reads `profile:default` as one scalar, not a mapping).
 *
 * @param {string} line one marker line
 * @param {number} colon index of its first `:` (-1 when absent)
 * @returns {string|null}
 */
function unreadableKeyReason(line, colon) {
	if (line.startsWith("?")) return "declares an explicit (?) key";
	if (colon <= 0) return null;
	const raw = line.slice(0, colon);
	if (/^[!&*]/.test(raw)) return "declares a tagged, anchored or aliased key";
	if (raw.startsWith('"') && raw.includes("\\")) {
		return "declares a double-quoted key with an escape";
	}
	const key = markerKey(raw);
	const after = line[colon + 1];
	if (
		key &&
		MARKER_KEYS.includes(key.name) &&
		after !== undefined &&
		!/[ \t\r]/.test(after)
	) {
		return `declares ${key.name} with no blank after the colon`;
	}
	return null;
}

/**
 * The raw values of the top-level contract keys in a marker, keyed by the
 * name the reader recognises (plain, one pair of quotes without escapes, or
 * blanks before the colon). Stops with a refusal at the first such key
 * declared twice, and at any key form unreadableKeyReason rejects.
 *
 * @param {string} markerText
 * @returns {{values: Record<string,string>, profileSpelledBare: boolean, refusal: string|null}}
 */
function readMarkerKeys(markerText) {
	const values = {};
	let profileSpelledBare = false;
	for (const line of markerText.split("\n")) {
		const colon = line.indexOf(":");
		const refusal = unreadableKeyReason(line, colon);
		if (refusal) return { values, profileSpelledBare, refusal };
		const key = colon > 0 ? markerKey(line.slice(0, colon)) : null;
		if (!key || !MARKER_KEYS.includes(key.name)) continue;
		if (Object.hasOwn(values, key.name)) {
			return {
				values,
				profileSpelledBare,
				refusal: `declares ${key.name} more than once`,
			};
		}
		values[key.name] = line.slice(colon + 1);
		if (key.name === "profile") profileSpelledBare = key.bare;
	}
	return { values, profileSpelledBare, refusal: null };
}

const PLAIN_KEY = /^\w[\w.-]*$/;

/**
 * Whether `rest` (text after a complete scalar) is only blanks, or blanks
 * then a `#` comment — the only tails YAML allows after a scalar.
 * @param {string} rest
 * @returns {boolean}
 */
function blankOrComment(rest) {
	const t = rest.trimStart();
	return t === "" || (t.startsWith("#") && rest.length > t.length);
}

/**
 * Index of the quote closing the one-line quoted scalar that opens `text`,
 * or -1. Double-quoted scalars with a `\` escape are not read (-1);
 * single-quoted `''` is the escaped quote.
 * @param {string} text starts with `'` or `"`
 * @returns {number}
 */
function quotedEnd(text) {
	if (text.startsWith('"')) return text.includes("\\") ? -1 : text.indexOf('"', 1);
	let i = 1;
	while (i < text.length) {
		if (text[i] === "'" && text[i + 1] === "'") i += 2;
		else if (text[i] === "'") return i;
		else i++;
	}
	return -1;
}

/**
 * Shape of a mapping value or sequence item: `empty` when nothing but a
 * comment follows (YAML null, or a nested block on the next lines). Only a
 * one-line plain or quoted scalar is read; flow collections, block scalars,
 * anchors, aliases, tags, directives and a plain scalar holding `: ` are not.
 * @param {string} v text after `: ` or `- `
 * @returns {{ok: boolean, empty: boolean}}
 */
function valueShape(v) {
	const t = v.trimStart();
	if (blankOrComment(v)) return { ok: true, empty: true };
	if (t.startsWith("'") || t.startsWith('"')) {
		const e = quotedEnd(t);
		return { ok: e > 0 && blankOrComment(t.slice(e + 1)), empty: false };
	}
	if (/^[[\]{}#&*!|>%@`,]/.test(t) || /^[-?:](?:\s|$)/.test(t)) {
		return { ok: false, empty: false };
	}
	const c = t.search(/\s#/);
	const body = (c === -1 ? t : t.slice(0, c)).trimEnd();
	const ok = !body.includes(": ") && !body.includes(":\t") && !body.endsWith(":");
	return { ok, empty: false };
}

/**
 * Where the key of a `key: value` line ends, for a plain key or a one-line
 * quoted key without escapes; -1 when the line has no such key.
 * @param {string} content line without indentation
 * @returns {number} index of the key's `:`
 */
function keyColon(content) {
	let end = content.indexOf(":");
	if (content.startsWith("'") || content.startsWith('"')) {
		const q = quotedEnd(content);
		if (q < 0) return -1;
		end = content.indexOf(":", q + 1);
		if (end < 0 || content.slice(q + 1, end).trim() !== "") return -1;
		return end;
	}
	if (end <= 0 || !PLAIN_KEY.test(content.slice(0, end).trimEnd())) return -1;
	return end;
}

/**
 * Classify one non-blank, non-comment line (indentation removed).
 * @param {string} content
 * @returns {{kind: "entry"|"item"|null, opens: boolean, tabAfter: string|null}}
 */
function lineShape(content) {
	if (content === "-" || content.startsWith("- ")) {
		const v = valueShape(content.slice(1));
		return { kind: v.ok ? "item" : null, opens: v.empty, tabAfter: null };
	}
	const colon = keyColon(content);
	if (colon < 0) return { kind: null, opens: false, tabAfter: null };
	const after = content.slice(colon + 1);
	if (after.startsWith("\t")) {
		const key = markerKey(content.slice(0, colon));
		return { kind: null, opens: false, tabAfter: key ? key.name : null };
	}
	if (after !== "" && !after.startsWith(" ")) {
		return { kind: null, opens: false, tabAfter: null };
	}
	const v = valueShape(after);
	return { kind: v.ok ? "entry" : null, opens: v.empty, tabAfter: null };
}

/**
 * Place a line of the given indentation on the block stack: a deeper line
 * must follow an entry or item that opened a block; a shallower one must
 * return to an enclosing block. Mutates `stack`.
 * @param {{indent: number, kind: string|null}[]} stack
 * @param {number} indent
 * @param {boolean} open whether the previous line opened a block
 * @returns {boolean} false when YAML would reject the indentation
 */
function placeIndent(stack, indent, open) {
	if (open && indent > stack.at(-1).indent) {
		stack.push({ indent, kind: null });
		return true;
	}
	while (stack.length > 1 && indent < stack.at(-1).indent) stack.pop();
	return indent === stack.at(-1).indent;
}

/**
 * Why YAML would not read the marker as one block mapping whose lines this
 * reader understands, or null. Every non-blank, non-comment line must be a
 * `key: value` entry or a `- item` (nested only) with a one-line scalar or an
 * empty value opening a deeper block, indented with spaces consistently; one
 * leading `---` is allowed. A tab separating a contract key from its value
 * is named as such; every other line is refused as not a mapping entry.
 *
 * @param {string} markerText
 * @returns {string|null}
 */
function markerShapeError(markerText) {
	const state = { stack: [{ indent: 0, kind: "entry" }], open: false, started: false };
	const lines = markerText.split("\n");
	for (let n = 0; n < lines.length; n++) {
		const line = lines[n].endsWith("\r") ? lines[n].slice(0, -1) : lines[n];
		const error = shapeLineError(state, line, n + 1);
		if (error) return error;
	}
	return null;
}

/**
 * Check one marker line against the block state markerShapeError keeps,
 * and advance that state. Blank and comment lines, and one leading `---`
 * before any entry, are skipped.
 * @param {{stack: {indent: number, kind: string|null}[], open: boolean, started: boolean}} state
 * @param {string} line the line without its line break
 * @param {number} lineNo 1-based line number, for the refusal
 * @returns {string|null} the refusal, or null
 */
function shapeLineError(state, line, lineNo) {
	const content = line.trimStart();
	if (content === "" || content.startsWith("#")) return null;
	const indent = line.length - content.length;
	if (indent === 0 && content === "---" && !state.started) {
		state.started = true;
		return null;
	}
	const bad = `declares line ${lineNo}, which YAML would not read as a mapping entry`;
	if (line.slice(0, indent).includes("\t")) return bad;
	if (!placeIndent(state.stack, indent, state.open)) return bad;
	const shape = lineShape(content);
	if (shape.tabAfter && indent === 0 && MARKER_KEYS.includes(shape.tabAfter)) {
		return `declares ${shape.tabAfter} with a tab after the colon`;
	}
	const block = state.stack.at(-1);
	if (!shape.kind || (block.kind && block.kind !== shape.kind)) return bad;
	block.kind = shape.kind;
	state.open = shape.opens;
	state.started = true;
	return null;
}

/**
 * Validate a repository's marker file against the policy's marker contract.
 *
 * The marker is deliberately flat: top-level `key: value` lines. Only the
 * three contract keys are read; any other line is ignored. A contract key
 * declared twice refuses, in any spelling the reader recognises (plain,
 * one pair of quotes without escapes, blanks before the colon); any key form
 * it cannot match to YAML's reading refuses (see unreadableKeyReason), and
 * so does any marker YAML would not read as one block mapping of lines this
 * reader understands (see markerShapeError).
 * Otherwise Node would read the first and yaml.safe_load the last, and the
 * two sides of one policy would disagree. `schema` and
 * `authority`, when present, must equal the policy's marker contract.
 *
 * @param {string|null} markerText  contents of `.l9/org-birth-profile.yaml`
 * @param {object} [contract]  doc.profile_resolution.marker
 * @returns {{profile: string|null, error: string|null}}
 */
function parseMarker(markerText, contract = null) {
	if (typeof markerText !== "string" || !markerText.trim()) {
		return { profile: null, error: "declares no parseable profile" };
	}
	const read = readMarkerKeys(markerText);
	if (read.refusal) return { profile: null, error: read.refusal };
	const shapeError = markerShapeError(markerText);
	if (shapeError) return { profile: null, error: shapeError };
	const { values, profileSpelledBare } = read;
	// aa10386 read only the bare `profile:` spelling; a profile declared only
	// as `"profile":`, `'profile':` or `profile :` stays refused there and here.
	const declared = profileSpelledBare
		? profileValue(values.profile)
		: { value: null, refusal: null };
	if (declared.refusal) return { profile: null, error: declared.refusal };
	const profile = declared.value;
	if (!profile) {
		return { profile: null, error: "declares no parseable profile" };
	}
	for (const k of Object.keys(values)) {
		if (k !== "profile") values[k] = markerValue(values[k]);
	}
	const contractError = markerContractError(values, contract);
	if (contractError) return { profile: null, error: contractError };
	return { profile, error: null };
}

/**
 * The first contract key (every marker key but `profile`) whose declared
 * value differs from the policy's marker contract, as a refusal message.
 * An absent key is not a mismatch; no contract means nothing to check.
 * @param {Record<string,string>} values  declared marker values
 * @param {object|null} contract  doc.profile_resolution.marker
 * @returns {string|null}
 */
function markerContractError(values, contract) {
	if (!contract) return null;
	const key = MARKER_KEYS.find(
		(k) =>
			k !== "profile" && values[k] !== undefined && values[k] !== contract[k],
	);
	return key
		? `declares ${key} ${values[key] || "(empty)"}, expected ${contract[key]}`
		: null;
}

/**
 * Read the class name a repository declares in its marker file.
 *
 * Kept for callers that only need the name: null whenever parseMarker refuses
 * (no profile, a duplicated key). It never widens: a caller must not turn a
 * null from a PRESENT marker into the default class — classForRepo refuses.
 *
 * @param {string|null} markerText  contents of `.l9/org-birth-profile.yaml`
 * @returns {string|null}
 */
function parseClassMarker(markerText) {
	return parseMarker(markerText).profile;
}

/**
 * Match a destination path against a class pattern list.
 *
 * Patterns are exact paths or a single trailing `/**` directory prefix. Full
 * glob syntax is deliberately not supported: a birth contract that needs a
 * regex to explain what a repository receives is not a contract.
 *
 * @param {string[]} patterns
 * @param {string} dest
 * @returns {string|null} the matching pattern, or null
 */
function matchPattern(patterns, dest) {
	if (!Array.isArray(patterns)) return null;
	for (const pattern of patterns) {
		if (typeof pattern !== "string" || !pattern) continue;
		if (pattern === dest) return pattern;
		if (pattern.endsWith("/**")) {
			const prefix = pattern.slice(0, -2); // keep the trailing slash
			if (dest.startsWith(prefix)) return pattern;
		}
	}
	return null;
}

/**
 * Decide which class a repository belongs to.
 *
 * The contract is `profile_resolution` in policies/repo-classes.yml:
 * marker > operator override > overrides > default_class, and
 *
 *   marker unreadable                  -> UNRESOLVED. Never default.
 *   marker present + unparseable       -> REFUSED. Never default.
 *   marker present + unknown class     -> REFUSED. Never default.
 *   marker present + override disagrees-> REFUSED. The repository's own
 *                                         declaration is not overruled.
 *   marker present + known class       -> that class
 *   marker absent + operator override  -> the override (a defined class only)
 *   marker absent                      -> overrides, else default_class
 *
 * `default` is the WIDEST payload there is, so silently falling back to it
 * on a malformed marker turns a typo (`profile: non_constelation_python`) into
 * a broad-seeding candidate. An explicit declaration that cannot be honored
 * fails closed and is reported, not quietly widened. An operator override is
 * an operator statement, not authority over the repository: it chooses only
 * where the repository has not declared, and it never names an undefined class.
 *
 * Absence is different from malformation: a repository that never declared a
 * class has not made a statement to contradict.
 *
 * @param {object} doc  parsed policy document
 * @param {string} repoName  bare repository name (no owner)
 * @param {string|null} markerText  marker file contents, or null when ABSENT.
 *   An empty/whitespace string means the file exists but says nothing, which
 *   is a malformed declaration, not an absent one.
 * @param {{operatorClass?: string|null, markerError?: string|null}} [opts]
 *   markerError: the marker could not be read (anything but a 404).
 * @returns {{name: string|null, source: string, error: string|null,
 *   outcome: 'resolved'|'refused'|'unresolved'}}
 *   `error` non-null means the caller must skip (sweep) or fail (birth); it
 *   must never be treated as "use the default".
 */
function classForRepo(doc, repoName, markerText, opts = {}) {
	const { operatorClass = null, markerError = null } = opts || {};
	const markerPath = doc.marker_path || "class marker";
	const known = () => Object.keys(doc.classes).join(", ");
	const refused = (source, error) => ({
		name: null,
		source,
		error,
		outcome: "refused",
	});
	if (markerError) {
		return {
			name: null,
			source: "marker",
			error: `${markerPath} unreadable (${markerError})`,
			outcome: "unresolved",
		};
	}
	if (operatorClass != null && !Object.hasOwn(doc.classes, operatorClass)) {
		return refused(
			"operator input",
			`operator override names unknown class ${operatorClass} (known: ${known()})`,
		);
	}
	if (typeof markerText === "string") {
		const parsed = parseMarker(markerText, doc.profile_resolution?.marker);
		if (parsed.error) {
			return refused("marker", `${markerPath} is present but ${parsed.error}`);
		}
		const declared = parsed.profile;
		if (!Object.hasOwn(doc.classes, declared)) {
			return refused(
				"marker",
				`${markerPath} declares unknown class ${declared} (known: ${known()})`,
			);
		}
		if (operatorClass != null && operatorClass !== declared) {
			return refused(
				"marker",
				`operator override ${operatorClass} disagrees with ${markerPath} class ${declared}; ` +
					"the repository's declaration is not overruled",
			);
		}
		return { name: declared, source: "marker", error: null, outcome: "resolved" };
	}
	if (operatorClass != null) {
		return {
			name: operatorClass,
			source: "operator input",
			error: null,
			outcome: "resolved",
		};
	}
	const overrides = doc.overrides || {};
	if (repoName && Object.hasOwn(overrides, repoName)) {
		return {
			name: overrides[repoName],
			source: "org override",
			error: null,
			outcome: "resolved",
		};
	}
	return { name: null, source: "default", error: null, outcome: "resolved" };
}

/**
 * Resolve one class into a fully-defaulted profile.
 *
 * null/absent resolves to default_class — that is the policy's answer for a
 * repository that declared nothing (classForRepo returns name null). A NAMED
 * class that is not defined always throws (`profile_resolution
 * .unknown_class_defaults: false`): the default is the widest payload, so a
 * silent fallback would widen exactly what a typo meant to narrow.
 *
 * @param {object} doc  parsed policy document
 * @param {string|null|undefined} className  null/absent resolves to default_class
 * @param {{strict?: boolean}} [_opts] accepted for compatibility; every call
 *   is strict.
 * @returns {{name: string, description: string, seed_categories: string[],
 *   inherit: string[], forbid: string[], remote_apply: object,
 *   mandatory_files_waive: string[], resolved_from: string}}
 */
function resolveProfile(doc, className, _opts = {}) {
	let name = className;
	let resolvedFrom = "marker";
	if (!name) {
		name = doc.default_class;
		resolvedFrom = "default (no marker)";
	} else if (!Object.hasOwn(doc.classes, name)) {
		throw new Error(
			`unknown repo class ${className} (known: ${Object.keys(doc.classes).join(", ")})`,
		);
	}
	const cls = doc.classes[name];
	return {
		name,
		description: cls.description || "",
		seed_categories: Array.isArray(cls.seed_categories)
			? [...cls.seed_categories]
			: [],
		inherit: Array.isArray(cls.inherit) ? [...cls.inherit] : [],
		forbid: Array.isArray(cls.forbid) ? [...cls.forbid] : [],
		remote_apply: { ...(cls.remote_apply || {}) },
		mandatory_files_waive: Array.isArray(cls.mandatory_files_waive)
			? [...cls.mandatory_files_waive]
			: [],
		resolved_from: resolvedFrom,
	};
}

/**
 * Apply a profile to an already-built payload.
 *
 * INHERIT dests are dropped silently — GitHub supplies them, so a copy in the
 * repository is duplication the org would then need a second synchronizer to
 * clean up. FORBID dests throw: reaching one means the category set and the
 * prohibition list disagree, which is a configuration bug, and a birth engine
 * that quietly drops a forbidden file hides the bug instead of fixing it.
 *
 * @param {Record<string,string>} payload  mutated in place
 * @param {object} profile  from resolveProfile
 * @returns {{payload: Record<string,string>, inherited: string[]}}
 */
function applyProfile(payload, profile) {
	const inherited = [];
	const violations = [];
	for (const dest of Object.keys(payload)) {
		const forbidden = matchPattern(profile.forbid, dest);
		if (forbidden) {
			violations.push(`${dest} (forbid ${forbidden})`);
			continue;
		}
		if (matchPattern(profile.inherit, dest)) {
			inherited.push(dest);
			delete payload[dest];
		}
	}
	if (violations.length) {
		throw new Error(
			`seed payload violates repo class ${profile.name}: ${violations.join(", ")} — ` +
				"organization CI targeting is not distributed into the repository",
		);
	}
	return { payload, inherited };
}

/**
 * Mandatory-file paths this class is not held to.
 * @param {object} profile
 * @param {string} path
 * @returns {boolean}
 */
function waivesMandatoryFile(profile, path) {
	return matchPattern(profile.mandatory_files_waive, path) != null;
}

// ── Read-only mandatory-file coverage (preflight-scheduled.yml) ──────────────
// The monthly preflight used to call a repository "seeded" when it carried
// both .github/CODEOWNERS and .github/dependabot.yml, whatever its class. A
// self_governed repository waives both, and Cursor-Governance is excepted
// outright, so that number was raw presence, not compliance. The functions
// below assess the same policy enforce-policies.yml enforces — class from
// marker > override > default, the class's `mandatory_files_waive`, the
// policy's repo `exceptions`, and the repository's policy opt-out marker —
// without ever turning an unread path into "present" or "missing".

// enforce-policies.yml skips a repository carrying this file ("opted out")
// before any settings or mandatory-file check; only a 404 means absent there.
const POLICY_OPT_OUT_PATH = ".l9/no-policy-enforcement";

const VERDICTS = Object.freeze({
	PRESENT: "required-present",
	MISSING: "required-missing",
	WAIVED: "waived",
	UNOBSERVED: "unobserved",
});

const statusOf = (e) => e?.status || "error";

/**
 * Paths that meet one mandatory entry, canonical path first.
 * `satisfied_by` names alternates (a root CODEOWNERS meets `.github/CODEOWNERS`).
 * A missing or malformed list throws: an unreadable alternate is not "no alternate".
 * @param {{path?: string, satisfied_by?: string[]}} entry
 * @returns {string[]}
 */
function satisfyingPaths(entry) {
	const canonical = entry?.path;
	if (typeof canonical !== "string" || !canonical) {
		throw new Error("mandatory-files entry has no path");
	}
	if (entry.satisfied_by === undefined) return [canonical];
	const extra = entry.satisfied_by;
	if (
		!Array.isArray(extra) ||
		extra.length === 0 ||
		extra.some((p) => typeof p !== "string" || !p || p === canonical)
	) {
		throw new Error(
			`mandatory-files entry ${canonical} has an unreadable satisfied_by list`,
		);
	}
	return [canonical, ...extra];
}

/**
 * Read one mandatory entry. Any present satisfying path meets it. A 404 on
 * every path is missing. An unreadable path is unobserved only when no
 * satisfying path is present — a present alternate still meets the entry.
 * @param {{path: string, satisfied_by?: string[]}} entry
 * @param {(path: string) => Promise<string|null>} readText
 */
async function readMandatoryEntry(entry, readText) {
	const paths = satisfyingPaths(entry);
	let unreadable = null;
	for (const candidate of paths) {
		try {
			const text = await readText(candidate);
			if (text !== null) {
				return {
					path: entry.path,
					verdict: VERDICTS.PRESENT,
					detail: candidate === entry.path ? "" : `satisfied by ${candidate}`,
				};
			}
		} catch (e) {
			if (!unreadable) unreadable = statusOf(e);
		}
	}
	if (unreadable) {
		return {
			path: entry.path,
			verdict: VERDICTS.UNOBSERVED,
			detail: `unreadable (${unreadable})`,
		};
	}
	return { path: entry.path, verdict: VERDICTS.MISSING, detail: "404" };
}

/**
 * Assess one repository's mandatory files against its class.
 *
 * @param {object} o
 * @param {object} o.doc          parsed repo-classes policy (loadRepoClasses)
 * @param {object} o.filesPolicy  parsed policies/mandatory-files.yml
 * @param {string} o.repoName     bare repository name
 * @param {(path: string) => Promise<string|null>} o.readText  file contents;
 *   null ONLY for a 404. Any other failure (403, 5xx, not a file) throws with
 *   `.status`, and the path is unobserved — never present, never missing.
 * @returns {Promise<{repo: string, status: 'exempt'|'opted-out'|'unresolved'|'assessed',
 *   className: string|null, reason: string|null,
 *   files: Array<{path: string, verdict: string, detail: string}>}>}
 */
async function assessMandatoryFiles({ doc, filesPolicy, repoName, readText }) {
	const files = Array.isArray(filesPolicy?.files) ? filesPolicy.files : null;
	if (
		!files?.length ||
		files.some((f) => typeof f?.path !== "string" || !f.path)
	) {
		// A policy that names no paths would make every repository vacuously
		// compliant; that is an unreadable policy, not an empty obligation.
		throw new Error("mandatory-files policy declares no readable files list");
	}
	const exception = (filesPolicy.exceptions || []).find(
		(e) => e?.repo === repoName,
	);
	if (exception) {
		return {
			repo: repoName,
			status: "exempt",
			className: null,
			reason: `mandatory-files exception: ${exception.reason || "no reason recorded"}`,
			files: files.map((f) => ({
				path: f.path,
				verdict: VERDICTS.WAIVED,
				detail: "repo exception",
			})),
		};
	}
	const unresolved = (reason) => ({
		repo: repoName,
		status: "unresolved",
		className: null,
		reason,
		files: files.map((f) => ({
			path: f.path,
			verdict: VERDICTS.UNOBSERVED,
			detail: "class unresolved",
		})),
	});
	// An opted-out repository is outside mandatory-file enforcement, so it is
	// outside the compliance denominator too. An opt-out nobody could read is
	// neither: the repository is unobserved, never compliant.
	let optOut;
	try {
		optOut = await readText(POLICY_OPT_OUT_PATH);
	} catch (e) {
		return unresolved(`${POLICY_OPT_OUT_PATH} unreadable (${statusOf(e)})`);
	}
	if (optOut !== null) {
		return {
			repo: repoName,
			status: "opted-out",
			className: null,
			reason: `${POLICY_OPT_OUT_PATH} present — opted out of policy enforcement`,
			files: files.map((f) => ({
				path: f.path,
				verdict: VERDICTS.WAIVED,
				detail: "policy opt-out",
			})),
		};
	}
	let markerText;
	try {
		markerText = await readText(doc.marker_path);
	} catch (e) {
		return unresolved(`${doc.marker_path} unreadable (${statusOf(e)})`);
	}
	const decided = classForRepo(doc, repoName, markerText);
	if (decided.error) return unresolved(decided.error);
	const profile = resolveProfile(doc, decided.name);
	const out = [];
	for (const f of files) {
		if (waivesMandatoryFile(profile, f.path)) {
			out.push({
				path: f.path,
				verdict: VERDICTS.WAIVED,
				detail: `waived by class ${profile.name}`,
			});
			continue;
		}
		out.push(await readMandatoryEntry(f, readText));
	}
	return {
		repo: repoName,
		status: "assessed",
		className: profile.name,
		reason: decided.source,
		files: out,
	};
}

/**
 * Reduce per-repo assessments to an honest coverage summary.
 *
 * Denominator: repositories that are neither excepted, nor opted out of
 * policy enforcement, nor without any applicable required path. An
 * unobserved repository (an unreadable opt-out marker included) stays IN the
 * denominator (it is not demonstrably compliant) and is listed separately.
 * Zero eligible repositories yields `pct: null`, never 100%.
 *
 * @param {Array<Awaited<ReturnType<typeof assessMandatoryFiles>>>} assessments
 */
function summarizeMandatoryCoverage(assessments) {
	const s = {
		total: assessments.length,
		exempt: [],
		optedOut: [],
		notApplicable: [],
		compliant: [],
		noncompliant: [],
		unobserved: [],
		eligible: 0,
		pct: null,
	};
	for (const a of assessments) {
		if (a.status === "exempt") {
			s.exempt.push({ repo: a.repo, reason: a.reason });
			continue;
		}
		if (a.status === "opted-out") {
			s.optedOut.push({ repo: a.repo, reason: a.reason });
			continue;
		}
		if (a.status === "unresolved") {
			s.unobserved.push({ repo: a.repo, reasons: [a.reason] });
			continue;
		}
		const required = a.files.filter((f) => f.verdict !== VERDICTS.WAIVED);
		if (!required.length) {
			s.notApplicable.push({
				repo: a.repo,
				reason: `class ${a.className} waives every mandatory path`,
			});
			continue;
		}
		const missing = required
			.filter((f) => f.verdict === VERDICTS.MISSING)
			.map((f) => f.path);
		const unread = required.filter((f) => f.verdict === VERDICTS.UNOBSERVED);
		if (missing.length) {
			s.noncompliant.push({
				repo: a.repo,
				className: a.className,
				missing,
				unobserved: unread.map((f) => f.path),
			});
		} else if (unread.length) {
			s.unobserved.push({
				repo: a.repo,
				reasons: unread.map((f) => `${f.path} ${f.detail}`),
			});
		} else {
			s.compliant.push(a.repo);
		}
	}
	s.eligible = s.compliant.length + s.noncompliant.length + s.unobserved.length;
	s.pct = s.eligible
		? Math.round((100 * s.compliant.length) / s.eligible)
		: null;
	return s;
}

/**
 * Render the summary as report findings. `level` is 'info' only when the
 * required coverage is demonstrably high: >= 90% compliant AND nothing
 * unobserved. A policy that could not be read is reported, never scored.
 *
 * @param {ReturnType<typeof summarizeMandatoryCoverage>|null} s
 * @param {{policyError?: string|null}} [opts]
 * @returns {{level: 'info'|'warn', line: string, sections: string[]}}
 */
function describeMandatoryCoverage(s, { policyError = null } = {}) {
	if (policyError || !s) {
		return {
			level: "warn",
			line: `Mandatory-file compliance: UNOBSERVED — policy unreadable (${policyError || "no summary"}); no repository counted compliant`,
			sections: [],
		};
	}
	const tail =
		`${s.noncompliant.length} missing a required file, ${s.unobserved.length} unobserved, ` +
		`${s.exempt.length} exempt, ${s.notApplicable.length} not applicable` +
		(s.optedOut.length ? `, ${s.optedOut.length} opted out` : "");
	const line =
		s.eligible === 0
			? `Mandatory-file compliance: no eligible repositories (${s.total} active; ${tail}) — compliance not computed`
			: `Mandatory-file compliance: ${s.compliant.length}/${s.eligible} eligible repos (${s.pct}%) — ${tail}`;
	const level =
		s.eligible > 0 && s.pct >= 90 && s.unobserved.length === 0
			? "info"
			: "warn";
	const sections = [];
	if (s.noncompliant.length) {
		sections.push(
			`## Missing required files\n\n${s.noncompliant
				.map(
					(r) =>
						`- \`${r.repo}\` (class \`${r.className}\`): ${r.missing.map((p) => `\`${p}\``).join(", ")}` +
						(r.unobserved.length
							? `; unobserved: ${r.unobserved.map((p) => `\`${p}\``).join(", ")}`
							: ""),
				)
				.join("\n")}`,
		);
	}
	if (s.unobserved.length) {
		sections.push(
			`## Unobserved — not counted as compliant\n\n${s.unobserved
				.map((r) => `- \`${r.repo}\`: ${r.reasons.join("; ")}`)
				.join("\n")}`,
		);
	}
	if (s.exempt.length || s.optedOut.length || s.notApplicable.length) {
		sections.push(
			`## Exempt / not applicable — outside the denominator\n\n${[
				...s.exempt,
				...s.optedOut,
				...s.notApplicable,
			]
				.map((r) => `- \`${r.repo}\`: ${r.reason}`)
				.join("\n")}`,
		);
	}
	return { level, line, sections };
}

module.exports = {
	DEFAULT_CLASSES_PATH,
	MODES,
	parseJsonInYaml,
	loadRepoClasses,
	validateDistributionPolicy,
	parseMarker,
	parseClassMarker,
	classForRepo,
	matchPattern,
	resolveProfile,
	applyProfile,
	waivesMandatoryFile,
	satisfyingPaths,
	readMandatoryEntry,
	POLICY_OPT_OUT_PATH,
	VERDICTS,
	assessMandatoryFiles,
	summarizeMandatoryCoverage,
	describeMandatoryCoverage,
};
