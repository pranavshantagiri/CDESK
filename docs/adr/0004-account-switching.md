# 0004 / Keep account selection local to the picker

The normal Windows launcher can force one account. Changing global environment variables or editing its script would also affect unrelated terminals. Copying credentials would give CDESK unnecessary access to secrets.

Follow the existing launcher at startup. For an explicit alternate selection, run the native Windows Claude executable with a child-only CLAUDE_CONFIG_DIR. Refuse a conflicting inherited authentication override or missing native executable. Return to the launcher's profile on restart. Clear search and cached results on each change.

Profile folders are labels, not proof of authentication. Claude Code handles login and expiry. Existing Claude processes retain their original environment. A future daemon must bind each process to its launch profile.

See [Claude Code authentication](https://code.claude.com/docs/en/authentication).
