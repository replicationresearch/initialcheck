# Prompts

`reprocrowd_interpretation.md` is *Replication Research*'s copy of ReproCrowd's
[interpretation prompt](https://github.com/forrtproject/reprocrowd-app/blob/main/backend/src/reprocrowd/prompts/interpretation.md)
with its [brief for reviewers](https://github.com/forrtproject/reprocrowd-app/blob/main/backend/src/reprocrowd/prompts/interpretation_reviewers.md),
both taken at `99690bbd`. CHECK_RUNBOOK.md Step 3 runs it.

**Our changes:** under "Ground each finding", an example of how to cite results of
a linked check, because ReproCrowd often rejected answers without it; and the
section "Name the main results". The answer is a scope note
with the topic `Main results`, which `_tools/import_reprocrowd.py` reads. Keep that
topic and the placeholders `$citation_sources`, `$instructions`, `$schema` and
`$context`.

When the ReproCrowd version changes (Step 3), compare our copy with the prompt and
the brief of that version and take over what changed.

ReproCrowd's prompt is under the MIT License:

```
MIT License

Copyright (c) 2026 ReproCrowd (FORRT) contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
