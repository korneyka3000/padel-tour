## What and why

<!-- Two or three sentences: what changes for the user or the code, and why now. Link the spec or issue. -->

## Where to look

<!-- The 2–3 places where a mistake is most likely, as file:line, and why. Mention every new
     noqa / ty: ignore / Any / cast and every new dependency here. -->

-

## How it was checked

- [ ] `ruff check`, `ruff format --check`, `ty check`, `pytest` pass locally
- [ ] `web/`: `npm run check`, `npm run lint`, `npm test`, `npm run build` (if touched)
- [ ] New behaviour has tests; a bug fix has a test that failed before the fix
- [ ] Manual run:

## Deliberately not done

<!-- What is out of scope and where it is tracked. Write "Nothing" if nothing. -->
