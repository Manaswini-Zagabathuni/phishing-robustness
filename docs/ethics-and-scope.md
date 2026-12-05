# Ethics and Scope

This project evaluates the robustness of machine-learning phishing-URL detectors
for **defensive, educational** purposes within a course. These guardrails bind
both the code and the people running it.

## Hard rules

1. **URLs are inert strings.** They are loaded from local files and manipulated
   as text only.
2. **No network activity on URLs or hosts.** No visiting, fetching, DNS
   resolution, ping, WHOIS, screenshotting, or any other contact — directly or
   through a third-party service.
3. **No content execution or rendering.** No downloading, opening, rendering, or
   executing of website content, scripts, or payloads.
4. **No targeting of live or deployed systems.** Perturbation experiments run
   only against *our own* models on authorized data. The project does not build
   or document techniques for evading a deployed/production detector or for
   attacking any real site or service.
5. **Authorized data only.** Datasets are used only when we are authorized to use
   them, with provenance recorded in [`../data/README.md`](../data/README.md).
6. **No fabricated results.** Numbers are produced only by code that was actually
   run, and are written to the results log by that code — never edited by hand.

## Rationale

A detector's weaknesses should be understood so defenses can be strengthened.
Measuring decision stability under label-preserving, string-level changes is a
diagnostic. Keeping everything offline and model-local ensures the work cannot
function as, or be repurposed into, an operational attack tool.

## Out of scope

- Any live-site interaction or reconnaissance.
- Generating phishing content, lures, or deceptive pages.
- Tooling intended to bypass real anti-phishing products.
- Collecting, scraping, or distributing data we are not authorized to handle.
