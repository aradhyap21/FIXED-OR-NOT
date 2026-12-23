# Checklist

## Before every release

Automatic, on every pull request:

- [ ] No keys in the files or history
- [ ] Python and web tests pass, including the real container
- [ ] No serious known problem in a package

By hand:

- [ ] `python -m fakefix start` opens from the printed link, and the link fails the second time
- [ ] Each example ends as it should: agree, disagree, all fail
- [ ] A fix goes into the file, and Undo brings the old one back
- [ ] A wrong "What makes it crash?" shows the message next to that box and keeps your work
- [ ] The public build plays all three recordings
- [ ] Nothing overflows and titles stay on one line at 320, 390 and 1280 px, in light and dark
- [ ] Everything works by keyboard, and with motion turned off
- [ ] No errors in the browser console
- [ ] If the engine changed: `python -m fakefix record-demos`. If the practice set changed: `python -m fakefix sample`
- [ ] BUGS, DECISIONS and ROADMAP are up to date

## Security, when the server, sandbox or AI code changes

- [ ] A new address has the session check, listed fields and a test
- [ ] No new place that the server or the page can call
- [ ] Nothing from a request reaches a shell or a file path unchecked
- [ ] Nothing from the AI is trusted before it is tested
- [ ] The table in [SECURITY.md](../SECURITY.md) is still true

## After publishing

- [ ] The live site opens and plays a recording
- [ ] If not, follow [ROLLBACK.md](ROLLBACK.md)

## Once, on GitHub

- [ ] Settings, Pages: source is GitHub Actions
- [ ] Settings, Security: private reports, secret scanning and Dependabot are on
- [ ] Settings, Branches: `main` needs a pull request and a passing test
- [ ] Choose a licence. Without one, nobody else may reuse the code
