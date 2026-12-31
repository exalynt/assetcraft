# Writing Docqet docs

Read this, then the file for the space of the doc you're writing. This file
and those say what the format holds. Before writing a new doc, decide
whether to write it, and which type it is, with `docqet guide`, as
[Deciding with the guide](SKILL.md#deciding-with-the-guide) says. Then write
each field as `docqet guide <type> --writing` says, or one field, as
`docqet guide <type> <field>` does.

| Docs                          | Types                                                                | File                                           |
| ----------------------------- | -------------------------------------------------------------------- | ---------------------------------------------- |
| Problem docs                  | Personas and problems                                                | [problem-docs.md](problem-docs.md)             |
| Product docs                  | Areas, features, capabilities, rules, concepts, entries, initiatives | [product-docs.md](product-docs.md)             |
| Technical docs                | Mechanisms, components, archetypes and technical rules               | [technical-docs.md](technical-docs.md)         |
| Gaps, tradeoffs and decisions | Gaps, tradeoffs and decisions, each on docs above                    | [gaps-and-decisions.md](gaps-and-decisions.md) |

## Every doc

- **Frontmatter is the doc.** Everything tools read is a YAML field. The body
  is optional free Markdown for anything more worth saying, in any shape. No
  heading in a body means anything, and nothing reads it. A doc with no body is
  complete.
- **No fact in both.** The body says more than the fields. It doesn't repeat
  them.
- **Every doc starts with `docqet`**, its type, which is what makes the file a
  Docqet doc, **then `id`**. Then comes a `name`, and for every doc but a
  decision, which has its `question`, a `description`. The ID is how everything else names it, so it stays the same
  when the file is renamed or moved, or the name changes.
- **Where a file is means nothing.** Put a new doc where the project keeps
  others of its type, named after its ID. In a new project, use the
  recommended layout: a folder per type in `docqet/`: `areas/`, `features/`,
  `capabilities/`, `rules/`, `concepts/`, `entries/`, `personas/`, `problems/`,
  `initiatives/`, `mechanisms/`, `components/`, `archetypes/`,
  `gaps/`, `tradeoffs/` and `decisions/`. Subfolders
  inside any of them are yours to use, and mean nothing to tools. The name is what it's called.
  The description says what it is, in a sentence or two of at most 200
  characters, and for a concept its definition. A decision's question is held
  to the same. Anything more goes in the body.
- **Fields go in the order below.** Leave out any that aren't required and
  have nothing to say. `docqet check` reports a missing required field, an
  unknown one, or a value the format doesn't allow.
- **Field names, IDs and values are kebab case**: `room-booking`,
  `confused-with`, `ga`. A link is a reference, `<type>:<id>`:
  `rule:no-double-booking`. A link is written in the more concrete doc and
  names the more general one: see [links](#links).
- **Text values are Markdown.** A short one can be plain. A longer one uses
  `>-` to fold its lines into one paragraph. One with paragraphs or a list
  uses `|`. A list of sentences is a YAML list, one string per item, never a
  Markdown list in one string.
- **Relative links** in text resolve from the doc's file, so moving a file
  can break them. Only frontmatter link fields and annotations are
  relationships. Links in text are for readers.
- **Nothing private.** Docs are checked in, so they never hold secrets,
  accounts, a real person's details, or real client data.

## Links

Every link points one way, and is written once, in the more concrete doc,
naming the more general one. Across spaces that's toward why: code →
technical → product → problem, skipping a space when there's nothing between.
Within a space it's up: a capability names its feature, and a feature its
area. Docqet works out every reverse link, so each page shows both
directions.

Every link field reads as a sentence from the doc that writes it, in plain
words anyone can follow: a feature *solves* a problem, and a capability is
*within* a feature and *follows* a rule.

```text
area       follows      product rules, for every feature in it
feature    within       an area
           solves       problems, each with how and through capabilities
capability within       a feature
           used-by      personas
           included-in  initiatives
           follows      product rules
           uses         concepts and entries
initiative for          personas
problem    felt-by      personas
rule       uses         concepts
concept    confused-with concepts
entry      is           a concept
           within       an entry
component  within       a component
           is           an archetype
           serves       capabilities
           follows      technical rules
           meets        outcomes
mechanism  follows      technical rules
           meets        outcomes
gap        on           capabilities, or mechanisms and components
           affects      an outcome, or a rule of its kind
tradeoff   on           capabilities, features and areas, or mechanisms and components
           affects      an outcome
decision   on           any of those, personas and problems
           affects      an outcome
contribution to         a capability another project of the product declares
```

Every link is a reference, `<type>:<id>`, the same in frontmatter as in an
annotation: `follows: [rule:no-double-booking]`. A product doc's ID names one
thing across the whole product, rules and concepts included. A component's,
mechanism's, gap's or tradeoff's is its project's own.

To go the other way, such as finding which capabilities follow a rule, use
`docqet show rule:no-double-booking`: it lists the docs that link to it and
the code that points at it.

## Several projects

Projects in the same product, named in `docqet.yaml`, add up to one picture
of the product. Each product doc is declared in exactly one of them, and the
others never declare it again:

- **Before creating a product doc**, check whether another project already
  declares it, with `docqet list <type> --product`. If one does, link to its
  ID. A second declaration is a `duplicate-id` that fails
  `docqet check --product` in both projects.
- **To say this project's part of another project's capability**, write a
  contribution, in `docqet/contributions/`: `docqet: contribution`,
  `to: capability:<id>`, and a body saying the part, with no ID, name,
  description, links or level. One per capability.
- **Annotate the code** with the capability or rule it builds,
  whichever project declares it.
- **Where this project's part falls short of the capability's level**, write a
  gap on the capability here, never a level of its own. A link the
  capability needs, such as a rule your part follows, is a change to the
  project that declares it: tell the user.
- Links and annotations naming docs declared elsewhere are advisory
  `defined-elsewhere` findings. `docqet check --product` reads the other
  projects from the server and settles them, failing on any no project
  declares.
- A product rule only other projects' capabilities or areas follow can be
  declared here. It's an advisory `followed-elsewhere` finding, which
  `docqet check --product` settles the same way, failing when nothing in any
  project follows it.
- An area another project declares can follow rules for your features too:
  `docqet show feature:<id> --product` says which, and how it stands on each.
  Where each feature has code of its own, give your evidence for those rules
  a `scope:`, as [annotations.md](annotations.md) says.
