// Examples shown on the Launch LP and the mvp LP (owner, 2026-12-03, D-191).
// Names, tags, descriptions, titles and summaries are the company site's own data; add no facts here.
// Each picture is the public first view of the service's own site, captured on 2026-12-03. It shows only what that site shows to anyone.
import projects from '$lib/corporate/projects.json';
import caseData from '$lib/corp/cases.json';
import nighttable from '$lib/assets/images/lp-shot-nighttable.png?enhanced';
import lashmie from '$lib/assets/images/lp-shot-lashmie.png?enhanced';
import marubatsu from '$lib/assets/images/lp-shot-marubatsu.png?enhanced';
import hojinInfo from '$lib/assets/images/lp-shot-hojin-info.png?enhanced';

// The four services the owner named, in the owner's order. Other services are not shown.
const shots = [
	{ id: 'nighttable', image: nighttable },
	{ id: 'lashmie', image: lashmie },
	{ id: 'marubatsu', image: marubatsu },
	{ id: 'hojin-info', image: hojinInfo }
];

export const ownedExamples = shots.map(({ id, image }) => {
	const project = projects.find((item) => item.id === id && item.kind === 'owned');
	if (!project || !project.url) throw new Error(`Missing owned service: ${id}`);
	return {
		id,
		name: project.name,
		tag: project.tag,
		description: project.description,
		url: project.url,
		image
	};
});

// The cases the company site shows as large cards. No period, team, role or client name is carried over.
export const caseExamples = caseData
	.filter((item) => item.featured)
	.map(({ slug, industry, title, summary }) => ({ slug, industry, title, summary }));

// Same sentence as the company site's cases section (src/lib/corp/content.ts).
export const caseNote = '企業名は非公開で掲載しています。';
