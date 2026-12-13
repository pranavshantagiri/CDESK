# 0003 / Keep appearance preferences local

The session picker needs an optional theme choice without setup or changes to Claude profiles. Use Textual palettes and save only the selected name under the user's CDESK directory on confirmation. A separate settings database or per-profile configuration would add unnecessary setup. If the file is missing or invalid the picker uses Tokyo Night Storm. A failed save still allows a temporary change.
