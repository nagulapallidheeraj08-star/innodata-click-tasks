# Review (Claude-assisted), 1 Dec 2026

## osc8-hyperlink-styling: REJECTED
- With color off, click.echo, click.secho and CliRunner output keep the link codes.
- click.formatting.term_len counts a link labelled "docs" as 37 characters.
- click.wrap_text can split inside the link code and break it.
- These repeat the main faults of terminal-hyperlink-styling, rejected earlier.
- 32 fail-to-pass tests and a mutation score of 12/12 did not catch them.
