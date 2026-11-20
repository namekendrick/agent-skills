# personal

Skills for working with Claude, not for any one product. Enable this plugin at user scope only, so no product repo declares it:

```sh
claude plugin install personal@agent-skills --scope user
```

| Skill | Use it to |
|---|---|
| `/handoff` | Compact the conversation into a handoff document for another session or agent |
| `/teach` | Learn a topic over several sessions, in a teaching workspace |
| `/to-questionnaire` | Turn a decision you can't answer alone into a questionnaire for someone who can |
| `/wait-what` | Ask for the last message again, simpler |
| `writing-for-agents` | Write or edit skills, `CLAUDE.md` and other documents agents read. Claude can reach for it on its own, and `flow`'s `retro` uses it when it's installed |

Derived from [mattpocock/skills](https://github.com/mattpocock/skills) under the MIT license; see `LICENSE` and the pack's `CREDITS.md`.
