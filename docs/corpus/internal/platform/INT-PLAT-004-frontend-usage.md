---
doc_id: INT-PLAT-004
title: "Service Catalog Frontend Usage"
category: internal
source_type: devportal-authored
source_url: null
source_version: "afd3f23"
retrieved_date: null
license: internal-original
content_hash: 522a4e49e90efe8aedc31daeaf0e0c5d1e36f96e6a22d05b84a1c1a8680b9eed
last_verified_date: 2026-12-21
tags:
  - frontend
  - service-catalog
  - user-interface
  - validation
  - error-handling
trust_level: high
status: "active"
---

# Service Catalog Frontend Usage

## Accessing the application

The FastAPI application serves the frontend entry page at `/`. Static frontend assets are mounted under `/static`. The page title and interface identify the application as DevPortal AI and the current view as the Service Catalog.

The frontend is implemented with plain HTML, CSS, and JavaScript. The JavaScript uses the Fetch API to call same-origin endpoints.

## Initial loading and API status

On page startup, the frontend:
1. Binds event handlers.
2. Requests `/health`.
3. Requests `/services`.
4. Displays the API status as online when the health response contains `status: "ok"`; otherwise it displays a degraded/offline state as appropriate.

The catalog displays loading, error, empty, no-search-match, and populated-list states.

## Browsing the catalog

The catalog list displays each service's name, status, owner, and technology stack. Selecting a service requests `/services/{service_id}` and displays:
- Service ID
- Name
- Status
- Owner
- Technology stack
- Repository reference
- Documentation reference
- Creation timestamp

The Refresh control reloads the service list. Search filters the already-loaded list on the client by name, owner, technology stack, status, repository URL, and documentation URL. Search is case-insensitive and matches a substring. A clear-search action resets the query.

## Registering a service

The Register Service action opens a form with:
- Name
- Owner
- Status
- Technology stack
- Repository URL (optional)
- Documentation URL (optional)

The frontend trims field values and performs client-side required-field checks for name, owner, status, and technology stack. Empty optional URL fields are sent as `null`.

On submission, the frontend sends `POST /services` with a JSON request body. On success, it closes the modal, reloads the catalog, selects the saved service, displays its details, and shows a success message.

## Editing a service

The Edit Service action opens the form populated with the selected service's current values. Saving sends `PUT /services/{service_id}` with the full service payload. On success, the frontend reloads the list, displays the updated details, and shows a success message.

There is no delete control in the inspected HTML/JavaScript.

## Validation and error handling

The frontend handles server responses as follows:
- **404:** displays a not-found error for a missing service or stale selected item.
- **409:** associates the duplicate-name conflict with the name field.
- **422:** displays the server validation message and any field-specific errors that can be mapped to known form fields.
- **Network failure:** reports that the API cannot be reached and suggests checking that the server is running.

List and detail failures expose retry actions. A feedback banner can be dismissed; where a retry callback exists, it can rerun the failed operation. The form disables its submit button while a request is in progress and restores the button state afterward.

## Rendering and link safety

The JavaScript builds service-list elements using DOM APIs and assigns service-provided values through `textContent`. It does not use `innerHTML` to render service data.

Repository and documentation references are rendered as clickable links only when the parsed URL protocol is HTTP or HTTPS. Links open in a new tab with `rel="noopener noreferrer"`. Non-empty local placeholders or other non-HTTP(S) values are displayed as text.

## Operational notes

- The frontend expects the API and static assets to be served by the same FastAPI application origin.
- Search is client-side and operates on the currently loaded catalog; it is not a server-side search endpoint.
- The frontend supports create and edit workflows, but no delete workflow.
- The inspected source establishes UI behaviour, not visual design details from the stylesheet.

## Source basis

- `frontend/index.html`
- `frontend/app.js`
- `backend/app/main.py`
