# 0002 / Follow the active Claude launcher

Accepted for Phase 1.

A Windows launcher can override the inherited Claude configuration directory. Reading the environment alone can show conversations that the launcher cannot resume.

Read simple absolute directory assignments in the selected batch launcher, including paths based on %USERPROFILE%. Fall back to the environment and then the default directory. Show one profile at a time and recheck it before launching.

Running the launcher during discovery could have side effects. Combining all profiles would expose unrelated conversations. Static inspection keeps startup local but cannot predict conditional scripts or changes to the launcher after validation.
