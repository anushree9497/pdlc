---
name: sp.pdlc-registry
description: Show or update the service registry — all microservices, APIs, patterns, dependencies.
---

# Service Registry

Display and manage the microservices service registry.

## Instructions

1. Read `.pdlc/service-registry.yaml`.

2. For each service, show:
   - **Name** and description
   - **Tech stack** (e.g., dotnet-8, dotnet-9)
   - **APIs exposed** (endpoints)
   - **APIs consumed** (dependencies on other services)
   - **Coding patterns** (CQRS, Repository, etc.)
   - **Database**

3. If registry is empty or missing:
   "No services registered. Run `pdlc discover --auto` to scan Azure DevOps repos."

4. If user asks to add/update a service, modify `.pdlc/service-registry.yaml` directly.

## Context Files
- `.pdlc/service-registry.yaml`
