"use strict";

/**
 * What a registry PR branch (`birth-registry/*`, `org-registry/*`) carries beyond the
 * registration its registrar wrote. Shared by the birth registrar
 * (repo-birth-bootstrap.yml) and the organization admission (ops/org-admission.js).
 *
 * registry-admission.yml adds one commit of its own: the decision packet, which names the
 * pull request it is on. That commit is not foreign work. A branch whose registration is
 * still current keeps it. A stale branch is advanced without it: the packet was for another
 * subject, and the workflow adds a new one.
 */

const PACKET_SUBJECT =
	/^feat\(admission\): v\d+\.\d+\.\d+ decision packet for pull request #\d+$/;
const PACKET_PATH =
	/^docs\/semantic-foundation\/v\d+\.\d+\.\d+\/admission-decision\.json$/;

/** Whether *commit* adds one decision packet and changes nothing else. */
async function isDecisionCommit(github, { owner, repo, commit }) {
	if (!PACKET_SUBJECT.test(commit.commit.message.split("\n")[0])) return false;
	const { data } = await github.rest.repos.getCommit({
		owner,
		repo,
		ref: commit.sha,
	});
	const files = data.files || [];
	return (
		data.parents?.length === 1 &&
		files.length === 1 &&
		files[0].status === "added" &&
		PACKET_PATH.test(files[0].filename)
	);
}

/**
 * Sort the commits a branch carries beyond the base.
 *
 * @returns {Promise<{foreign: object[], decided: boolean}>} `foreign`: commits neither the
 *   registrar nor the decision job made; `decided`: the branch ends in a decision packet
 */
async function readBranch(github, { owner, repo, commits, subject }) {
	const foreign = [];
	let decided = false;
	for (const commit of commits) {
		decided = false;
		if (commit.commit.message.startsWith(subject)) continue;
		decided = await isDecisionCommit(github, { owner, repo, commit });
		if (!decided) foreign.push(commit);
	}
	return { foreign, decided };
}

/** Whether writing the registration again over the branch's own tree changes nothing. */
async function registrationIsCurrent(github, { owner, repo, headTree, tree }) {
	const { data } = await github.rest.git.createTree({
		owner,
		repo,
		base_tree: headTree,
		tree,
	});
	return data.sha === headTree;
}

module.exports = { readBranch, registrationIsCurrent };
