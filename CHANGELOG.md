# Unreleased

- Link Early Alpha 4 and its Scoop shell startup fix from the project page.

- Link the published Early Alpha 3 ZIP, setup instructions and preview controls from the project overview.

- Update the development previews and link provider setup from the public README. No release change.

- Refresh the project overview with separate installation paths for the preview and development branch. The application code on main is unchanged.

- Extend the Claude smoke check to reopen the same native terminal in F8 and verify a live redraw.

- Find picker commands with Ctrl+P and optionally override shortcuts in a local TOML file.

- Add a workstation with a host sidebar, clickable tabs, split panes, focused input and independent shell or Claude launches.

- Render terminal output inside Textual, forward keys and paste, and pause hidden panes.

- Verify that a second CDESK picker reconnects to the same Claude host and receives fresh output after resizing.

- Reuse a Windows terminal client for repeated pane reads, input and resize requests.

- Check a profile's sign-in status with Ctrl+S inside Accounts without switching profiles.

- Preserve the launcher's process environment when creating ConPTY children. Verify F7 against the installed Claude welcome screen using an isolated profile.

- Launch persistent Claude sessions and reconnect from F7. Display program, profile and working directory. Clear finished terminals without stopping active ones.

- Run Windows terminals under independent cdeskd hosts and reconnect through versioned local named pipes.

- Inspect cached marketplace source and component declarations without loading plugin code.

- Search user and assistant messages on demand with F6 and resume a matching conversation.

- Added an experimental Rust terminal owner with ConPTY input, resize, exit status and bounded output across viewer disconnects.

- Browse local skills, plugins and marketplace catalogs under F4.

- Switch existing Claude profiles with F3, identify shared histories and start a chat with Ctrl+N. Alternate profiles use a child-only configuration directory.

- Defined no-logout account switching as a Phase 1 milestone.

- Refresh recent sessions every ten seconds while the search box is empty and focused.

- Press F2 to preview four picker skins and remember a choice locally.

- Reuse unchanged session summaries on refresh and drop missing files from memory.

- Follow simple Windows Claude launcher profile overrides and stop resume if the active profile changes.

- Added workspace path validation and a terminal report for Windows.
- Added a PowerShell setup script and Windows CI.
- Added a recent Claude session picker with keyboard search, refresh and native resume.
- Track byte offsets across scrollback eviction and verify simultaneous terminals with separate profile environments.
