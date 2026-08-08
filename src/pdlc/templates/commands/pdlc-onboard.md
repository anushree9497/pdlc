---
name: sp.pdlc-onboard
description: Generate a new-developer onboarding guide. No Python — YOU read the code and create it.
---

# New Developer Onboarding Guide

Create a practical onboarding guide for developers new to this service.

## Instructions

1. Read the codebase and generate `docs/ONBOARDING.md`:

   ```markdown
   # Onboarding: <service-name>

   ## 1. What This Service Does
   <2-3 sentence summary>

   ## 2. Local Setup (5 minutes)
   <step by step: clone, restore, database, run>

   ## 3. Code Structure
   <folder tree with explanations>

   ## 4. How to Add a Feature
   <step by step: create controller, service, repository, model, test>

   ## 5. How to Write Tests
   <example test, how to run>

   ## 6. Coding Rules
   <patterns to follow, things to avoid>

   ## 7. Useful Links
   <wiki, boards, CI/CD, contacts>
   ```

2. Save to `docs/ONBOARDING.md`.

## Rules
- Target: developer who knows C# but not this project
- Use actual file paths and class names from the repo
- Each section under 10 lines
- Include exact commands to run
