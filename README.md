# Governed AI capability briefing

This repository contains a public, self-contained capability briefing about
governed AI discovery and controlled operational proofs.

It intentionally contains no customer material, source transcripts, system
maps, or engagement working papers. This is a deliberately tiny public
repository: the whole repository, not only the Pages artifact, is treated as
public.

## Local preview

From the repository root:

```powershell
python -m http.server 8000
```

Then open `http://localhost:8000/presentations/governed-ai-discovery/`.

## Publishing boundary

The verifier runs on every pull request and every push to `main`. It permits
only the declared public source files, rejects extra files and symlinks, and
checks for common credential, private-key, and local-path disclosures. Only
`main` can build and deploy the allowlisted Pages artifact.

This guard is not permission to disclose material. Do not add customer or
engagement-specific content here; review every substantive change before it is
merged. It is a release control, not data-loss prevention: public branches are
public as soon as they are pushed, so confidential source material must remain
in private repositories.
