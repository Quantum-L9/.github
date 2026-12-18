"use strict";

const {
	applyProfile,
	classForRepo,
	DEFAULT_CLASSES_PATH,
	loadRepoClasses,
	resolveProfile,
} = require("./repo-class-profile.js");
const {
	probeRepoShape,
	renderDependabot,
	shapeFromRoot,
	shapeOfDirectory,
} = require("./render-dependabot.js");
const { renderCoderabbit } = require("./render-coderabbit.js");

/**
 * Build the consumer-repo seed payload from the canonical files in this repo.
 *
 * Mirrors ops/sync-org-files.sh. Consumer-only files live in policies/.
 * Used by seed-governance.yml and auto-seed-new-repo.yml.
 *
 * Default `all` is the DEFAULT_CATEGORIES set. Opt-in extras (`labels`)
 * stay parseable but are not in `all`. Missing-only: an existing consumer
 * file is left untouched. CI workflows are not in the payload. Canonical CI
 * is Quantum-L9/l9-ci-core `.github/workflows/org-ci.yml`.
 *
 * The payload MATERIALIZES only what needs repository-local bytes.
 * `community-health` is SECURITY.md alone (consumer-specific advisory
 * routing). CODE_OF_CONDUCT.md, CONTRIBUTING.md, SUPPORT.md, FUNDING.yml and
 * VULNERABILITY_REPORT.yml are INHERIT: GitHub serves them org-wide, so they
 * are never in the payload. Modes: docs/REPO_BIRTH_PROFILES.md.
 *
 * @param {object} opts
 * @param {typeof import('fs')} opts.fs
 * @param {string[]} [opts.categories]  subset of ALL_CATEGORIES; default DEFAULT
 * @param {string} [opts.repository]  owner/name — rewrite SECURITY / contact_links
 * @param {object} [opts.profile]  resolved repo-class profile (ops/repo-class-profile.js).
 *   When given and `categories` is not explicitly passed, the profile's
 *   `seed_categories` decide the category set. INHERIT dests are dropped
 *   (GitHub supplies them org-wide); a FORBID dest throws.
 * @param {object} [opts.repoShape]  the consumer's root shape
 *   (ops/render-dependabot.js shapeFromRoot / probeRepoShape). Required when
 *   the `dependabot` category is active: dependabot.yml is rendered for the
 *   shape (ADR docs/adr/0019-dependabot-managed-rendered.md), and a missing
 *   shape throws rather than rendering github-actions only.
 *
 * Every source an activated category names is required. A missing or
 * non-file source throws before any caller writes, so a deleted template can
 * never shrink the payload into a smaller "seeded" result.
 * @returns {Record<string, string>} destPath → file contents
 */

// ── Policy-derived catalog ──────────────────────────────────────────────────
// Every category, destination, source, realization and retirement below is
// read from policies/repo-classes.yml (`seed_categories`,
// `retired_seed_categories`, `surfaces`). This module owns the algorithms —
// read, render, rewrite, select — never the decisions. The exported names are
// kept for callers; their values are derived, not authored here.
const DISTRIBUTION_POLICY = loadRepoClasses(
	require("node:fs"),
	require("node:path").join(__dirname, "..", DEFAULT_CLASSES_PATH),
);

const destinationsOf = (cat) =>
	DISTRIBUTION_POLICY.seed_categories[cat].destinations;

// The default class's categories are what `all` means.
const DEFAULT_CATEGORIES = Object.freeze([
	...DISTRIBUTION_POLICY.classes[DISTRIBUTION_POLICY.default_class]
		.seed_categories,
]);

// Active categories outside `all`: selectable by name, never by default.
const OPT_IN_CATEGORIES = Object.freeze(
	Object.keys(DISTRIBUTION_POLICY.seed_categories).filter(
		(c) => !DEFAULT_CATEGORIES.includes(c),
	),
);

// RETIRED — the names stay so a request fails closed. Canonical CI is
// `l9-ci-core/.github/workflows/org-ci.yml`.
const RETIRED_CATEGORIES = Object.freeze(
	Object.keys(DISTRIBUTION_POLICY.retired_seed_categories),
);

const ALL_CATEGORIES = Object.freeze([
	...DEFAULT_CATEGORIES,
	...OPT_IN_CATEGORIES,
]);

const destsOf = (cat) => Object.freeze(destinationsOf(cat).map((d) => d.dest));

// The one community-health file with consumer-specific content.
const COMMUNITY_HEALTH_MATERIALIZED = destsOf("community-health");

// Both PR templates, by name. A template added to this repository is not
// distributed until the policy names it.
const PR_TEMPLATES_MATERIALIZED = destsOf("pr-templates");

// The issue forms, by name. The directory is never swept: a form added to
// this repository is not distributed until the policy names it, and a named
// form that disappears fails the build.
const ISSUE_TEMPLATES_MATERIALIZED = destsOf("issue-templates");

// Retained exports, no longer read by the builder: the issue-template sweep
// they described is gone, and the CI dests are not seeded by anything. Kept
// because callers outside this repository are not known.
const SKIP_ISSUE_TEMPLATES = Object.freeze([
	"bug_report.yml",
	"feature_request.yml",
	"EXAMPLE.md",
]);

const PYTHON_LINT_DEST = ".github/workflows/l9-lint-test.yml";
const STOCK_BIOME_SCHEMA = "https://biomejs.dev/schemas/2.5.8/schema.json";

const ADVISORY_INBOX_STOCK =
	"https://github.com/Quantum-L9/.github/security/advisories/new";
const ADVISORY_POLICY_STOCK =
	"https://github.com/Quantum-L9/.github/security/policy";

function parseCategories(raw) {
	if (
		raw == null ||
		String(raw).trim() === "" ||
		String(raw).trim() === "all"
	) {
		return [...DEFAULT_CATEGORIES];
	}
	const wanted = String(raw)
		.split(/[,\s]+/)
		.map((s) => s.trim())
		.filter(Boolean);
	const unknown = wanted.filter((c) => !ALL_CATEGORIES.includes(c));
	if (unknown.length) {
		throw new Error(
			`unknown seed categor(ies): ${unknown.join(", ")} (allowed: ${ALL_CATEGORIES.join(", ")}, all)`,
		);
	}
	return wanted;
}

// One read, no prior existence check: the read itself is the proof. ENOENT
// (missing) and EISDIR (a directory) both fail the build.
function readRequired(fs, path) {
	try {
		return fs.readFileSync(path, "utf8");
	} catch (err) {
		throw new Error(
			`seed source ${path} is missing or not a file (${err.code || err.message}) — refusing to build an incomplete payload`,
		);
	}
}

function assertJsonInYaml(text, dest) {
	try {
		JSON.parse(text);
	} catch (err) {
		throw new Error(
			`governance pack ${dest} is not JSON-in-YAML: ${err.message}`,
		);
	}
}

function applyRepoPlaceholders(text, repository) {
	if (!repository || typeof text !== "string") return text;
	const advisory = `https://github.com/${repository}/security/advisories/new`;
	return text
		.split(ADVISORY_INBOX_STOCK)
		.join(advisory)
		.split(ADVISORY_POLICY_STOCK)
		.join(advisory);
}

/**
 * Managed seed files: kept equal to the managed version on every seed, so a
 * drifted or older copy is replaced rather than left as it is. Every other seed
 * file is missing-only. `.github/CODEOWNERS` is the org's `policies/CODEOWNERS`
 * rows with the repository's own lines kept ahead of them, so the org rows win
 * every path they name (last match wins; decideManagedCodeowners, ADR 0019
 * revision 2026-12-16). It is seeded whether or not the repository also
 * carries a root `CODEOWNERS` (GitHub reads `.github/CODEOWNERS` first, so the
 * managed file is the one that applies), and not at all when the platform-team
 * lookup fails.
 * `.github/dependabot.yml` is rendered per repository root, ADR
 * docs/adr/0019-dependabot-managed-rendered.md. A repository opts out of the
 * restore with `.l9/no-sync`.
 *
 * `.coderabbit.yaml` is deliberately NOT managed (ADR
 * docs/adr/0020-coderabbit-central-config-seeded.md): repositories carry their
 * own path_instructions and tools, which a restore would overwrite. It is
 * seeded missing-only, and `inheritance: true` lets the central
 * Quantum-L9/coderabbit file supply the shared exclusions.
 */
const MANAGED_SEED_PATHS = Object.freeze(
	Object.keys(DISTRIBUTION_POLICY.seed_categories).flatMap((cat) =>
		destinationsOf(cat)
			.filter((d) => d.realization === "managed")
			.map((d) => d.dest),
	),
);

// The marker that keeps managed destinations missing-only.
const MANAGED_OPT_OUT_MARKER =
	DISTRIBUTION_POLICY.surfaces.materialize.realizations.managed.opt_out_marker;

const PLATFORM_TEAM = "@Quantum-L9/platform";
const PLATFORM_ORG = "Quantum-L9";

/**
 * The first line of the org's managed CODEOWNERS block. Everything from this
 * line on in a seeded `.github/CODEOWNERS` is the previous managed block and is
 * replaced wholesale on a reseed, so a row removed from `policies/CODEOWNERS`
 * is retracted (ADR 0019, F-411-6). Only the lines above it are the
 * repository's own.
 */
const MANAGED_CODEOWNERS_HEADER_RE = /^\s*#\s*Managed by Quantum-L9\/\.github\b/;

/**
 * Whether `owner/name` lives outside the org. An org team can never hold access
 * to such a repository, so `@Quantum-L9/platform` is structurally unresolvable
 * there: that is a declared outcome, not an unresolved owner (audit F-411-1).
 * An empty or malformed repository is not known to be outside the org.
 */
function outsidePlatformOrg(repository) {
	const owner = String(repository || "").split("/")[0];
	if (!owner || !String(repository).includes("/")) return false;
	return owner.toLowerCase() !== PLATFORM_ORG.toLowerCase();
}

function codeownersRule(line) {
	const trimmed = String(line || "").trim();
	if (!trimmed || trimmed.startsWith("#")) return null;
	const parts = trimmed.split(/\s+/);
	return { path: parts[0], owners: parts.slice(1), line: trimmed };
}

// Owner tokens compare case-insensitively (GitHub team and user names do), and
// only whole tokens: `@Quantum-L9/platform-admins` is a different owner.
function isPlatformTeam(token) {
	return String(token).toLowerCase() === PLATFORM_TEAM.toLowerCase();
}

function namesPlatformTeam(line) {
	const rule = codeownersRule(line);
	return Boolean(rule && rule.owners.some(isPlatformTeam));
}

// Remove the whole `@Quantum-L9/platform` owner token, with the whitespace
// before it, from one rule line. The lookahead keeps `@Quantum-L9/platform-admins`
// and any other owner that merely starts with the team name.
const PLATFORM_TOKEN_RE = /\s+@Quantum-L9\/platform(?=\s|$)/gi;
function stripPlatformTeam(line) {
	return String(line)
		.replace(PLATFORM_TOKEN_RE, "")
		.replace(/[ \t]+$/g, "");
}

/**
 * Keep org CODEOWNERS rows and preserve repository-specific owner lines whose
 * path is not already an org row, placed before the org rows so the org rows
 * win every path they match (last match wins). When `@Quantum-L9/platform`
 * does not resolve for the repository, omit that team and keep `@cryptoxdog`.
 * A preserved line whose only owner is that unresolved team is dropped.
 * ADR docs/adr/0019-dependabot-managed-rendered.md, revision 2026-12-16.
 *
 * @param {string} orgText
 * @param {string|null|undefined} existingText
 * @param {{ teamResolves?: boolean }} [options]
 * @returns {{ text: string, unresolvedOwners: string[] }}
 */
function mergeManagedCodeowners(
	orgText,
	existingText,
	{ teamResolves = false } = {},
) {
	const unresolvedOwners = [];
	let org = String(orgText || "");
	if (!teamResolves && org.split("\n").some(namesPlatformTeam)) {
		unresolvedOwners.push(PLATFORM_TEAM);
		// An org row whose only owner was the unresolved team is dropped, not
		// emitted bare: a bare pattern unassigns ownership of every path it
		// matches (last match wins), which would undo a repository line above it
		// (audit F-411-3).
		org = org
			.split("\n")
			.flatMap((line) => {
				if (!namesPlatformTeam(line)) return [line];
				const stripped = stripPlatformTeam(line);
				const remaining = codeownersRule(stripped);
				return remaining && remaining.owners.length ? [stripped] : [];
			})
			.join("\n");
	}
	if (typeof existingText !== "string" || existingText.length === 0) {
		return { text: org, unresolvedOwners };
	}
	const orgPaths = new Set();
	for (const line of org.split("\n")) {
		const rule = codeownersRule(line);
		if (rule) orgPaths.add(rule.path);
	}
	// The previously seeded managed block (its header line and everything after
	// it) is the org's, not the repository's: it is replaced wholesale, so a row
	// removed from policies/CODEOWNERS is not kept as a repository line
	// (audit F-411-2, ADR 0019 F-411-6).
	const existingLines = existingText.split("\n");
	const headerAt = existingLines.findIndex((line) =>
		MANAGED_CODEOWNERS_HEADER_RE.test(line),
	);
	const repositoryLines =
		headerAt === -1 ? existingLines : existingLines.slice(0, headerAt);
	const kept = [];
	for (const line of repositoryLines) {
		const rule = codeownersRule(line);
		if (!rule || orgPaths.has(rule.path)) continue;
		let next = line.replace(/\s+$/g, "");
		if (!teamResolves && namesPlatformTeam(next)) {
			unresolvedOwners.push(PLATFORM_TEAM);
			next = stripPlatformTeam(next);
			const remaining = codeownersRule(next);
			if (!remaining || remaining.owners.length === 0) continue;
		}
		kept.push(next);
	}
	// CODEOWNERS is last-match-wins: repository lines go BEFORE the org rows, so
	// an org-protected path (/.github/, /.github/workflows/, CODEOWNERS, ...)
	// keeps its org owners even when a repository line such as `* @team` or
	// `/.github/* @team` also matches it. Repository lines still own every path
	// the org rows do not name.
	const text = kept.length
		? `${kept.join("\n")}\n${org.replace(/^\n+/, "")}`
		: org;
	return { text, unresolvedOwners: [...new Set(unresolvedOwners)] };
}

/**
 * Rewrite a seed payload's managed CODEOWNERS for this repository.
 * @returns {string[]} unresolved owners that must fail the seeder check
 */
function applyManagedCodeowners(payload, existingText, options = {}) {
	if (!payload || typeof payload[".github/CODEOWNERS"] !== "string") return [];
	const merged = mergeManagedCodeowners(
		payload[".github/CODEOWNERS"],
		existingText,
		options,
	);
	payload[".github/CODEOWNERS"] = merged.text;
	return merged.unresolvedOwners;
}

/** True when the repository team list shows platform with write access. */
function platformTeamResolves(teams) {
	if (!Array.isArray(teams)) return false;
	return teams.some((team) => {
		const slug = String(team?.slug || team?.name || "").toLowerCase();
		const permission = String(team?.permission || "").toLowerCase();
		return (
			slug === "platform" && ["push", "maintain", "admin"].includes(permission)
		);
	});
}

/**
 * Ask whether `@Quantum-L9/platform` holds write access to a repository.
 *
 * Only a complete, successful team listing is an answer. `resolves` when the
 * listing shows the team with push/maintain/admin; `absent` when every page was
 * read and it does not. Anything else — a thrown call (403, 404, 500, network),
 * a response that is not a list, or more pages than `maxPages` — is `unknown`,
 * never `absent` (L9-UNKNOWN-001): an unknown answer must not strip the team.
 *
 * A repository outside the org (`repository` given, owner not `Quantum-L9`)
 * is `outside_org` without a call: an org team can never hold access there
 * (audit F-411-1).
 *
 * @param {(q: {per_page: number, page: number}) => Promise<{data: unknown}>} listTeamsPage
 *   one page of `GET /repos/{owner}/{repo}/teams`
 * @param {{perPage?: number, maxPages?: number, repository?: string}} [o]
 * @returns {Promise<{state: 'resolves'|'absent'|'unknown'|'outside_org', error?: string}>}
 */
async function lookupPlatformTeam(
	listTeamsPage,
	{ perPage = 100, maxPages = 20, repository = "" } = {},
) {
	if (outsidePlatformOrg(repository)) return { state: "outside_org" };
	if (typeof listTeamsPage !== "function") {
		return { state: "unknown", error: "no team lookup available" };
	}
	try {
		for (let page = 1; page <= maxPages; page += 1) {
			const res = await listTeamsPage({ per_page: perPage, page });
			const data = res ? res.data : undefined;
			if (!Array.isArray(data)) {
				return { state: "unknown", error: "team listing is not a list" };
			}
			if (platformTeamResolves(data)) return { state: "resolves" };
			if (data.length < perPage) return { state: "absent" };
		}
		return {
			state: "unknown",
			error: `team listing exceeds ${maxPages} pages`,
		};
	} catch (err) {
		const status = err && err.status ? `${err.status} ` : "";
		return {
			state: "unknown",
			error: `${status}${(err && err.message) || String(err)}`.trim(),
		};
	}
}

/**
 * Decide a payload's managed CODEOWNERS from a team lookup — the one decision
 * every seed entrypoint shares.
 *
 * - `resolves` / `absent`: merge the repository lines into the org rows
 *   (`absent` omits the team and reports it unresolved).
 * - `outside_org`: the repository is not in the org, so the team can never
 *   resolve there. The team is omitted exactly as for `absent`, but that is
 *   the declared disposition for such a repository, not a failure: it is
 *   reported in `omittedOwners`, never in `unresolvedOwners` (audit F-411-1).
 * - `unknown` (or no lookup): fail closed. `.github/CODEOWNERS` is removed from
 *   the payload, so nothing writes it, and `lookupFailure` names why. The org
 *   owner is never stripped on a guess.
 *
 * @param {Record<string,string>} payload  mutated in place
 * @param {string|null} existingText  the repository's current .github/CODEOWNERS
 * @param {{state: string, error?: string}|null|undefined} teamLookup
 * @param {{kept?: boolean}} [o]  `kept`: the repository's CODEOWNERS will not
 *   be written (see `codeownersKept`); the decision is skipped.
 * @returns {{ unresolvedOwners: string[], lookupFailure: string|null,
 *   omittedOwners?: string[] }}  `omittedOwners` only for `outside_org`
 */
function decideManagedCodeowners(
	payload,
	existingText,
	teamLookup,
	{ kept = false } = {},
) {
	const none = { unresolvedOwners: [], lookupFailure: null };
	if (!payload || typeof payload[".github/CODEOWNERS"] !== "string") {
		return none;
	}
	// A CODEOWNERS that will be kept (an existing file, not managed: the
	// repository opted out with `.l9/no-sync`) is never written, so the owner
	// decision has no effect and fails nothing (audit F-420-1).
	if (kept) return none;
	const state = teamLookup && teamLookup.state;
	if (state === "outside_org") {
		const omittedOwners = applyManagedCodeowners(payload, existingText, {
			teamResolves: false,
		});
		return { unresolvedOwners: [], lookupFailure: null, omittedOwners };
	}
	if (state !== "resolves" && state !== "absent") {
		delete payload[".github/CODEOWNERS"];
		const why = (teamLookup && teamLookup.error) || "team lookup unavailable";
		return {
			unresolvedOwners: [],
			lookupFailure: `${PLATFORM_TEAM} lookup failed (${why}); .github/CODEOWNERS not written`,
		};
	}
	const unresolvedOwners = applyManagedCodeowners(payload, existingText, {
		teamResolves: state === "resolves",
	});
	return { unresolvedOwners, lookupFailure: null };
}

/**
 * Whether the repository's existing `.github/CODEOWNERS` is kept as it is:
 * present and not a managed path (`.l9/no-sync` opted the repository out), so
 * `selectSeedWrites` never writes it whatever the payload holds. A missing
 * file is written missing-only, and a managed one may be replaced, so neither
 * is kept.
 * @param {Record<string, string|null|true>} existingByPath
 * @param {readonly string[]} managed
 */
function codeownersKept(existingByPath, managed) {
	const dest = ".github/CODEOWNERS";
	return (
		dest in existingByPath &&
		existingByPath[dest] !== null &&
		!managed.includes(dest)
	);
}

/**
 * Decide which payload dests to write.
 * @param {Record<string, string>} payload
 * @param {Record<string, string|null|true>} existingByPath
 *   null/absent = missing (write);
 *   anything else = present (keep), except a managed path (see `managed`)
 *   whose current text is given and differs from the payload: replaced.
 * @param {object} [o]
 * @param {readonly string[]} [o.managed] managed paths to restore when they
 *   drift. Their existing value must be the current text (a string); `true`
 *   cannot be compared and fails closed. Omitted = missing-only for all.
 * CI callers are never overwritten. Canonical CI is
 * Quantum-L9/l9-ci-core `.github/workflows/org-ci.yml`.
 * @returns {{ writes: string[], replaced: string[], kept: string[] }}
 */
function selectSeedWrites(payload, existingByPath = {}, { managed = [] } = {}) {
	const writes = [];
	const replaced = [];
	const kept = [];
	for (const dest of Object.keys(payload)) {
		const existing = existingByPath[dest];
		if (!(dest in existingByPath) || existing === null) {
			writes.push(dest);
			continue;
		}
		if (managed.includes(dest)) {
			if (typeof existing !== "string") {
				throw new TypeError(
					`${dest} is managed: its current text is required to compare against the render`,
				);
			}
			if (existing !== payload[dest]) {
				writes.push(dest);
				replaced.push(dest);
				continue;
			}
		}
		kept.push(dest);
	}
	return { writes, replaced, kept };
}

// An explicit `categories` argument always wins, so a caller can still ask
// for a specific category set and get a loud FORBID error if that set
// contradicts the class. With no explicit argument the class decides.
function resolveCategories({ categories, profile = null } = {}) {
	const requested =
		categories == null && profile ? profile.seed_categories : categories;
	return Array.isArray(requested) ? requested : parseCategories(requested);
}

/**
 * Whether buildSeedPayload with these arguments renders dependabot.yml and
 * therefore needs the consumer's repoShape. Lets a caller probe the root only
 * when the class materializes dependabot.
 */
function seedNeedsRepoShape({ categories, profile = null } = {}) {
	return resolveCategories({ categories, profile }).includes("dependabot");
}

/**
 * Produce one destination's bytes as the policy describes it: read `source`,
 * or run the named `render`, then apply the declared `transform`.
 * @param {typeof import('fs')} fs
 * @param {{dest: string, source?: string, render?: string, transform?: string}} d
 * @param {{repository: string, repoShape: object|null}} ctx
 * @returns {string}
 */
function materializeDestination(fs, d, { repository, repoShape }) {
	let text;
	if (d.render === "dependabot") {
		if (!repoShape) {
			throw new Error(
				"seed category dependabot requires repoShape: .github/dependabot.yml is rendered per " +
					"repository root (ops/render-dependabot.js) and is never defaulted to github-actions only",
			);
		}
		text = renderDependabot({ fs, shape: repoShape, repository });
	} else if (d.render === "coderabbit") {
		// Missing-only (ADR docs/adr/0020-coderabbit-central-config-seeded.md):
		// the same render as the central Quantum-L9/coderabbit file.
		text = renderCoderabbit({ fs });
	} else {
		text = readRequired(fs, d.source);
	}
	if (d.transform === "advisory_url") {
		text = applyRepoPlaceholders(text, repository);
	}
	return text;
}

function buildSeedPayload({
	fs,
	categories,
	repository = "",
	profile = null,
	repoShape = null,
} = {}) {
	if (!fs) throw new Error("buildSeedPayload requires fs");
	const cats = resolveCategories({ categories, profile });
	const payload = {};

	for (const cat of cats) {
		// Fail closed, loudly. A retired category silently producing an empty
		// payload would read as "seeded, nothing to do" — the same false green the
		// whole distribution model was retired for.
		if (RETIRED_CATEGORIES.includes(cat)) {
			throw new Error(
				`seed category '${cat}' is RETIRED: Quantum-L9/.github no longer distributes CI. ` +
					"Canonical CI is Quantum-L9/l9-ci-core/.github/workflows/org-ci.yml, " +
					"enforced by a GitHub organization required-workflow ruleset.",
			);
		}
		if (!Object.hasOwn(DISTRIBUTION_POLICY.seed_categories, cat)) {
			throw new Error(`unknown seed category: ${cat}`);
		}
		for (const d of destinationsOf(cat)) {
			payload[d.dest] = materializeDestination(fs, d, {
				repository,
				repoShape,
			});
		}
	}

	for (const dest of Object.keys(payload)) {
		if (dest.startsWith(".github/governance/") && dest.endsWith(".yaml")) {
			assertJsonInYaml(payload[dest], dest);
		}
	}

	if (profile) applyProfile(payload, profile);

	return payload;
}

/**
 * Plan a seed into a local consumer checkout under the repository's class.
 *
 * This is the one policy path for a manual seed: the same marker > override >
 * default resolution as the Actions seeders, the same payload, the same
 * missing-only selection. ops/sync-org-files.sh calls it and writes nothing
 * on its own, so the shell entrypoint cannot drift from the class contract.
 *
 * @param {object} o
 * @param {typeof import('fs')} o.fs
 * @param {typeof import('path')} o.path
 * @param {string} o.consumerRoot  absolute path of the consumer checkout
 * @param {string} [o.repository]  owner/name; '' when the consumer has no remote
 * @param {string|string[]|null} [o.categories]  explicit categories; null/'all'
 *   lets the class decide. An explicit category the class forbids throws.
 * @param {{state: string, error?: string}|null} [o.teamLookup]  the
 *   `lookupPlatformTeam` answer for the repository. Without a `resolves` or
 *   `absent` answer the managed `.github/CODEOWNERS` is not planned at all and
 *   `codeownersFailure` says why — the same fail-closed decision as the seeders.
 * @returns {{profile: object, writes: string[], kept: string[], replaced: string[],
 *   inherited: string[], payload: Record<string,string>, unresolvedOwners: string[],
 *   codeownersFailure: string|null}}
 */
function planConsumerSeed({
	fs,
	path,
	consumerRoot,
	repository = "",
	categories = null,
	teamLookup = null,
}) {
	if (!fs || !path) throw new Error("planConsumerSeed requires fs and path");
	const classes = loadRepoClasses(fs);
	const markerFile = path.join(consumerRoot, classes.marker_path);
	// Absent and malformed are different answers: an absent marker resolves
	// through overrides to default; a present but unreadable one fails closed.
	const marker = fs.existsSync(markerFile)
		? fs.readFileSync(markerFile, "utf8")
		: null;
	const repoName = repository ? repository.split("/").pop() : null;
	const decided = classForRepo(classes, repoName, marker);
	if (decided.error) {
		throw new Error(`refusing to seed ${consumerRoot}: ${decided.error}`);
	}
	const profile = resolveProfile(classes, decided.name);
	if (decided.name) profile.resolved_from = decided.source;

	let explicit = null;
	if (Array.isArray(categories)) {
		explicit = categories;
	} else if (
		typeof categories === "string" &&
		!/^\s*(all)?\s*$/.test(categories)
	) {
		explicit = parseCategories(categories);
	}

	const categoriesForClass = explicit ?? profile.seed_categories;
	const payload = buildSeedPayload({
		fs,
		categories: categoriesForClass,
		repository,
		repoShape: seedNeedsRepoShape({ categories: categoriesForClass })
			? shapeOfDirectory({ fs, path, dir: consumerRoot })
			: null,
	});
	// Applied here rather than through `profile:` so the inherited list is
	// reportable. FORBID still throws, exactly as it does in the seeders.
	const { inherited } = applyProfile(payload, profile);

	// Managed paths are compared by text (replaced when they differ from the org
	// version), exactly as in the seeders; `.l9/no-sync` keeps them missing-only.
	const optedOut = fs.existsSync(
		path.join(consumerRoot, MANAGED_OPT_OUT_MARKER),
	);
	const managed = optedOut
		? []
		: MANAGED_SEED_PATHS.filter((p) => p in payload);
	const existingByPath = {};
	for (const dest of Object.keys(payload)) {
		const target = path.join(consumerRoot, dest);
		if (!fs.existsSync(target)) {
			existingByPath[dest] = null;
			continue;
		}
		existingByPath[dest] = managed.includes(dest)
			? fs.readFileSync(target, "utf8")
			: true;
	}
	// The same CODEOWNERS decision as the seeders (decideManagedCodeowners):
	// repository lines merged ahead of the org rows when the team answer is
	// known; no managed CODEOWNERS at all when it is not.
	const existingOwners =
		typeof existingByPath[".github/CODEOWNERS"] === "string"
			? existingByPath[".github/CODEOWNERS"]
			: null;
	// A repository outside the org gets the declared outside-org disposition
	// whatever listing was supplied (audit F-411-1).
	const lookup = outsidePlatformOrg(repository)
		? { state: "outside_org" }
		: teamLookup;
	const { unresolvedOwners, lookupFailure: codeownersFailure } =
		decideManagedCodeowners(payload, existingOwners, lookup, {
			kept: codeownersKept(existingByPath, managed),
		});
	const { writes, kept, replaced } = selectSeedWrites(payload, existingByPath, {
		managed,
	});
	return {
		profile,
		writes,
		kept,
		replaced,
		inherited,
		payload,
		unresolvedOwners,
		codeownersFailure,
	};
}

/**
 * CLI: `node ops/build-seed-payload.js --consumer <dir> [--repository o/n]
 *   [--categories all|a,b,...] [--dry-run]
 *   [--teams-tsv <file> | --teams-unavailable <reason>]`
 * `--teams-tsv` is the repository's complete team listing, one
 * `<slug>\t<permission>` per line (ops/sync-org-files.sh fetches it with
 * `gh api --paginate`). Without it the platform-team answer is unknown, so the
 * managed `.github/CODEOWNERS` is not written and the run exits 2 after the
 * other files (decideManagedCodeowners).
 * Writes missing destinations, and replaces a managed destination
 * (MANAGED_SEED_PATHS) that differs from the org version; any other existing
 * file is reported and kept.
 * Exit 2 on a refused target (malformed marker, FORBID hit, retired or
 * unknown category) so a wrapper cannot mistake a refusal for a clean run.
 */
function main(argv) {
	const fs = require("node:fs");
	const path = require("node:path");
	const args = {
		consumer: "",
		repository: "",
		categories: "all",
		dryRun: false,
		teamsTsv: "",
		teamsUnavailable: "",
	};
	const valued = {
		"--consumer": "consumer",
		"--repository": "repository",
		"--categories": "categories",
		"--teams-tsv": "teamsTsv",
		"--teams-unavailable": "teamsUnavailable",
	};
	for (let i = 0; i < argv.length; i += 1) {
		const a = argv[i];
		if (a === "--dry-run") {
			args.dryRun = true;
		} else if (a in valued) {
			i += 1;
			args[valued[a]] = argv[i] ?? "";
		} else {
			throw new Error(`unknown argument: ${a}`);
		}
	}
	if (args.categories === "") args.categories = "all";
	if (!args.consumer) throw new Error("--consumer <dir> is required");
	const consumerRoot = path.resolve(args.consumer);
	if (
		!fs.existsSync(consumerRoot) ||
		!fs.statSync(consumerRoot).isDirectory()
	) {
		throw new Error(`consumer repo path does not exist: ${consumerRoot}`);
	}
	// Templates are read by repo-relative path; the org root is this file's parent.
	process.chdir(path.resolve(__dirname, ".."));

	const plan = planConsumerSeed({
		fs,
		path,
		consumerRoot,
		repository: args.repository,
		categories: args.categories,
		teamLookup: teamLookupFromTsv(fs, args),
	});
	console.log(`class: ${plan.profile.name} (${plan.profile.resolved_from})`);
	for (const dest of plan.inherited)
		console.log(
			`  ~ ${dest} (inherited from the org .github repo; not copied)`,
		);
	for (const dest of plan.kept) console.log(`  = ${dest} (exists; kept)`);
	for (const dest of plan.writes) {
		if (!args.dryRun) {
			const target = path.join(consumerRoot, dest);
			fs.mkdirSync(path.dirname(target), { recursive: true });
			fs.writeFileSync(target, plan.payload[dest]);
		}
		const replacing = plan.replaced.includes(dest);
		let note = "";
		if (args.dryRun) note = replacing ? " (would replace)" : " (would write)";
		else if (replacing) note = " (replaced with the managed version)";
		console.log(`  ${args.dryRun ? "+" : "✓"} ${dest}${note}`);
	}
	if (!plan.writes.length && !plan.kept.length)
		console.log("  (nothing to materialize for this class)");
	const problems = [];
	if (plan.codeownersFailure) problems.push(plan.codeownersFailure);
	if (plan.unresolvedOwners && plan.unresolvedOwners.length) {
		problems.push(
			`seeded owner does not resolve: ${plan.unresolvedOwners.join(", ")}`,
		);
	}
	if (problems.length) throw new Error(problems.join("; "));
}

/**
 * The CLI's platform-team answer. A readable `--teams-tsv` listing is an
 * answer (`resolves` / `absent`); anything else is `unknown`.
 */
function teamLookupFromTsv(fs, { teamsTsv = "", teamsUnavailable = "" } = {}) {
	if (!teamsTsv) {
		return {
			state: "unknown",
			error: teamsUnavailable || "no team listing supplied (--teams-tsv)",
		};
	}
	let text;
	try {
		text = fs.readFileSync(teamsTsv, "utf8");
	} catch (err) {
		return {
			state: "unknown",
			error: `team listing unreadable: ${err.message}`,
		};
	}
	const teams = text
		.split("\n")
		.filter((line) => line.trim())
		.map((line) => {
			const [slug = "", permission = ""] = line.split("\t");
			return { slug: slug.trim(), permission: permission.trim() };
		});
	return { state: platformTeamResolves(teams) ? "resolves" : "absent" };
}

if (require.main === module) {
	try {
		main(process.argv.slice(2));
	} catch (err) {
		console.error(`❌ ERROR: ${err.message}`);
		process.exit(2);
	}
}

/**
 * Every path the seeders may write for this class, whatever subset a single
 * run requested. The branch gate proves an unsigned seed commit by its diff
 * touching only these paths, so a narrower explicit run still recognises the
 * branch a broader run built. dependabot.yml is named without rendering (its
 * bytes depend on the root; its path does not).
 */
function classSeedPaths({ fs, profile, repository = "" } = {}) {
	if (!profile) throw new TypeError("classSeedPaths requires a profile");
	const cats = resolveCategories({ profile });
	const rendered = buildSeedPayload({
		fs,
		profile,
		repository,
		categories: cats.filter((c) => c !== "dependabot"),
	});
	const paths = new Set(Object.keys(rendered));
	if (cats.includes("dependabot")) paths.add(".github/dependabot.yml");
	return [...paths].sort((a, b) => {
		if (a < b) return -1;
		return a > b ? 1 : 0;
	});
}

module.exports = {
	classSeedPaths,
	ALL_CATEGORIES,
	DEFAULT_CATEGORIES,
	OPT_IN_CATEGORIES,
	RETIRED_CATEGORIES,
	COMMUNITY_HEALTH_MATERIALIZED,
	PR_TEMPLATES_MATERIALIZED,
	ISSUE_TEMPLATES_MATERIALIZED,
	SKIP_ISSUE_TEMPLATES,
	PYTHON_LINT_DEST,
	STOCK_BIOME_SCHEMA,
	parseCategories,
	resolveCategories,
	seedNeedsRepoShape,
	buildSeedPayload,
	renderDependabot,
	renderCoderabbit,
	shapeFromRoot,
	probeRepoShape,
	selectSeedWrites,
	mergeManagedCodeowners,
	applyManagedCodeowners,
	platformTeamResolves,
	lookupPlatformTeam,
	outsidePlatformOrg,
	decideManagedCodeowners,
	codeownersKept,
	teamLookupFromTsv,
	MANAGED_SEED_PATHS,
	MANAGED_OPT_OUT_MARKER,
	applyRepoPlaceholders,
	planConsumerSeed,
};
