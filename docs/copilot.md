# How this repo uses GitHub Copilot

Titan Ready is built with GitHub Copilot. This page shows how, and maps each practice to the GH-300 exam domains.

## Repository instructions
`.github/copilot-instructions.md` gives Copilot the project's rules on every request in this repo: the stack, keyless authentication, no secrets in code, least-privilege roles, code style and the Research, Plan, Implement, Review (RPI) loop. Copilot Chat and agent mode read it automatically.

GH-300: prompt engineering and context.

## How each step is built (RPI)
1. **Research:** ask Copilot Chat to explain the relevant Azure service, and check the answer against Microsoft Learn.
2. **Plan:** ask Copilot for a plan (files, resources, tests) before any code is written.
3. **Implement:** write the code with Copilot completions or agent mode, one small change at a time.
4. **Review:** read every suggestion, run the tests, then ask Copilot to review the diff for bugs and security issues before committing.

GH-300: Copilot features (IDE, chat, agent mode, code review) and developer productivity.

## Responsible use
- Every suggestion is reviewed by a person before it is committed. Copilot can be wrong or out of date.
- Copilot never receives secrets: there are none in the repo, and authentication uses Microsoft Entra ID.
- Facts about Azure services are checked against Microsoft Learn, not taken from Copilot alone.

GH-300: responsible AI.

## Privacy and content exclusions
Content exclusions stop Copilot from reading chosen files. They are set in GitHub repository or organization settings and require Copilot Business or Enterprise. This repo keeps nothing sensitive in source control (Terraform state, plan files and azd environments are in `.gitignore`), so there is nothing to exclude. If you fork it into an organization, consider excluding `infra/*.tfvars` and any `.env` files.

GH-300: privacy fundamentals and content exclusions.

## Tests and security
Copilot is used to draft unit tests in `tests/` and to suggest fixes for issues that code scanning finds. Every generated test is run and read before it is kept.

GH-300: testing and security with Copilot.
