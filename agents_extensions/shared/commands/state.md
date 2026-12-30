Read Monitor orientation and list open issues.

```bash
curl -fsS 'http://localhost:8765/api/orient?lean=true'
gh issue list --state open --limit 10 --json number,title
```
