/** What each entry section shows and asks for. Field names match the backend's ProfileUpdate. */

const DATE_HELP = 'Like "Jun 2024", "06/2024" or "2024".';
const range = (start, end) => [start, end].filter(Boolean).join(" – ");

export const SECTION_CONFIG = {
  experience: {
    title: "Experience",
    singular: "experience",
    addLabel: "Add experience",
    empty: "No work experience was found. Add internships, jobs or freelance work if you have any.",
    fields: [
      { name: "title", label: "Job title" },
      { name: "organization", label: "Organization" },
      { name: "start_date", label: "Start", help: DATE_HELP, half: true },
      { name: "end_date", label: "End", help: `${DATE_HELP} Or "Present".`, half: true },
      { name: "description", label: "What you did", help: "One point per line.", multiline: true, rows: 5 },
      { name: "skills", label: "Skills used", help: "Separate them with commas." },
    ],
    summarize: (e) => ({
      title: e.title || e.organization || "Untitled experience",
      meta: [e.title ? e.organization : "", range(e.start_date, e.end_date)].filter(Boolean).join(" · "),
      lines: e.description,
      tags: e.skills,
      tagLabel: "Skills used",
    }),
  },
  projects: {
    title: "Projects",
    singular: "project",
    addLabel: "Add a project",
    empty: "No projects were found. Projects show what you can build, so add any you have.",
    fields: [
      { name: "name", label: "Project name" },
      { name: "description", label: "Description", help: "One point per line.", multiline: true, rows: 4 },
      { name: "technologies", label: "Technologies", help: "Separate them with commas." },
      { name: "links", label: "Links", help: "One link per line, like https://github.com/you/project.", multiline: true, rows: 2 },
    ],
    summarize: (e) => ({
      title: e.name || "Untitled project",
      meta: "",
      lines: e.description,
      tags: e.technologies,
      tagLabel: "Technologies",
      links: e.links,
    }),
  },
  education: {
    title: "Education",
    singular: "education entry",
    addLabel: "Add education",
    empty: "No education was found. Add your degree or diploma.",
    fields: [
      { name: "institution", label: "Institution" },
      { name: "degree", label: "Degree" },
      { name: "field_of_study", label: "Field of study" },
      { name: "start_year", label: "Start year", help: "Like 2021.", half: true, inputMode: "numeric" },
      { name: "end_year", label: "End year", help: 'A year, "Present" or "Expected 2026".', half: true },
      { name: "score", label: "Score", help: "CGPA or percentage, as on your resume." },
    ],
    summarize: (e) => ({
      title: e.institution || e.degree || "Untitled education",
      meta: [
        e.institution ? [e.degree, e.field_of_study].filter(Boolean).join(", ") : e.field_of_study,
        range(e.start_year, e.end_year),
        e.score,
      ]
        .filter(Boolean)
        .join(" · "),
      lines: "",
      tags: "",
    }),
  },
  certifications: {
    title: "Certifications",
    singular: "certification",
    addLabel: "Add a certification",
    empty: "No certifications were found.",
    fields: [
      { name: "name", label: "Certification" },
      { name: "issuer", label: "Issued by" },
      { name: "year", label: "Year", help: "Like 2024.", half: true, inputMode: "numeric" },
    ],
    summarize: (e) => ({
      title: e.name || "Untitled certification",
      meta: [e.issuer, e.year].filter(Boolean).join(" · "),
      lines: "",
      tags: "",
    }),
  },
};

export const SECTION_ORDER = ["experience", "projects", "education", "certifications"];
