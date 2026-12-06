# 1. Why This Pipeline Exists

A written rulebook is only useful if you read it. This pipeline turns a Markdown manuscript into an audio edition, so the same rules can be reviewed on a commute.

Everything runs on your own machine. The model is about 90 MB, and a 24,000-word book renders overnight on a laptop CPU.

# 2. What Gets Rewritten

Numbers and symbols are rewritten before the model sees them:

- A risk of $375 is read as dollars, not as a symbol.
- A session that opens at 9:30 AM ET is read as a time and a time zone.
- A range such as 10–11 is read as "10 to 11".
- A sequence such as sweep → structure → entry is read with pauses.

## 2.1 What Gets Skipped

Code blocks and tables are skipped, because they do not work as audio:

```text
this line is never spoken
```

| Stop | Contracts |
|------|-----------|
| 20   | 5         |

# 3. Disclosure

This edition is narrated with a synthetic voice. Say so in every store listing and in the file tags, e.g. in the comment field.
