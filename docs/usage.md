# Using claude-voice-kit

- [Install and first run](#install-and-first-run)
- [Hotkeys](#hotkeys)
- [Voice commands](#voice-commands)
- [Hands-free mode](#hands-free-mode)
- [When other audio is playing](#when-other-audio-is-playing)
- [Which terminals](#which-terminals)
- [Command-line tools](#command-line-tools)
- [Settings](#settings)
- [Resource use](#resource-use)
- [Troubleshooting](#troubleshooting)
- [Uninstall](#uninstall)

## Install and first run
```sh
git clone https://github.com/gobind-singh/claude-voice-kit.git ~/.claude-voice-kit && ~/.claude-voice-kit/install.sh
```
- **Requirements:** Apple Silicon Mac, [Homebrew](https://brew.sh), [Claude Code](https://claude.com/claude-code).
  macOS 14.2+ is needed to detect other audio; on older versions, messages are always spoken.
- **Installed by the script if missing:** `uv`, [Hammerspoon](https://www.hammerspoon.org), the Kokoro voice model, the
  Parakeet speech model.
- **Downloads:** about 1.8 GB, plus about 700 MB for the speech model unless [Handy](https://handy.computer) already
  downloaded it. Re-running the installer is safe and is how you update.

One-time steps after `✅ Installed.`:

| Step | Where |
|---|---|
| Allow Hammerspoon to control your keyboard | System Settings → Privacy & Security → **Accessibility** |
| Allow Hammerspoon to use the microphone | macOS asks the first time you hold Right ⌘ |
| Allow "System Audio Recording" for audio-level | macOS asks during install (volume check only; nothing recorded) |
| Restart your Claude Code sessions | your terminal |
| Check everything | `voicekit doctor` |

## Hotkeys
| Key | Does |
|---|---|
| **Right ⌘ (hold)** | after a soft tick (0.3 s), speak a voice command; release to run it. A pop-up (HUD) at the bottom of the screen shows listening → transcribing → the result and what was heard |
| ⌃⌥H | hands-free mode on/off |
| ⌃⌥V | Claude's voice on/off (mute) |
| ⌃⌥F | read the whole last reply or plan (press again to stop) |
| ⌃⌥N | skip to the next section |
| ⌃⌥R | repeat the last message |
| ⌃⌥S | stop speaking |
| ⌃⌥P | play messages held while other audio was playing |
| ⌃⌥K | read the selected text in any app |
| fn | stop speaking (fn is the usual dictation key, so you're never talked over) |

The microphone starts the moment you press Right ⌘, so your first word isn't lost. It only becomes a voice command
once the key has been held **on its own** for 0.3 s: then Claude stops talking, and the tick and "Listening…" pop-up
appear as soon as the microphone is really recording. Shortcuts such as Right ⌘ + Delete or Right ⌘ + C are typed
within that time: the audio is thrown away and nothing is shown (the orange microphone dot may flash briefly).
Recording continues 0.15 s after you let go, so the last word isn't clipped. To change the key,
the delay or the tick, set `push_to_talk` in `~/.config/claude-voice-kit/config.json`, then reload Hammerspoon:

```json
"push_to_talk": {"key": "right_cmd", "hold_ms": 300, "cue_sound": "Tink"}
```
`key` can be `right_cmd`, `right_option`, `right_shift` or `right_ctrl`. `cue_sound` is any macOS sound name, or `""` for none.

### Change your shortcuts
Every ⌃⌥ shortcut above can be changed or turned off. Three ways:
- **Menu bar icon → Keyboard shortcuts:** choose one, then press the new keys. **Esc** cancels; **Delete** turns it off.
- **Terminal:** `voicekit keys` lists them. `voicekit keys set read_full cmd+shift+F` changes one,
  `voicekit keys off read_selection` turns one off, and `voicekit keys reset` restores the defaults.
- **Config file:** `"shortcuts": {"read_full": "cmd+shift+F", "read_selection": null}` in
  `~/.config/claude-voice-kit/config.json`.

Write keys as modifiers plus one key: `ctrl` (⌃), `alt`/`option` (⌥), `shift` (⇧), `cmd` (⌘), then a letter, digit,
F1–F20, `space`, `return`, an arrow or punctuation. Shortcuts macOS or most apps already use (⌘Q, ⌘C, ⌘Space, …) and
keys already used by another kit action are refused with a message. `voicekit doctor` warns if a shortcut couldn't be
registered because another app holds it.

## Voice commands
Hold **Right ⌘**, or say **"hey Claude, …"** in hands-free mode.

| Area | Say |
|---|---|
| Overview | "what's happening" · "who needs me" · "what's api doing" |
| Approvals | "what's it asking" · "approve" · "yes approve" (for risky commands) · "always allow" · "deny" · "pick option 2" |
| Instruct | "tell reviewer to check the diff" · "tell it to run the tests" · "tell everyone to commit" (asks first) |
| Navigate | "switch to api" · "go to docs" |
| Control | "stop api" (asks first) · "clear api" · "compact" · "use sonnet in api" |
| Agents | "start an agent in api to fix the tests" · "name this one reviewer" |
| Leader | "start the leader" · "tell the leader to split the refactor between two agents" |
| Listening | "stop" · "repeat" · "read it all" · "next" · "faster" · "slower" · "mute Claude" · "hands free on" |

- **Agent names:** the herdr tab name, then the folder name ("api", or "api 2" when two share a folder), unless you name
  the agent yourself.
- **"It"** means the agent you mentioned last.
- **Unclear phrases** are passed to Claude Haiku, which picks the closest command. Turn this off with
  `control.ai_router: false`.

### Safety rules
- Voice only answers permission prompts that Claude Code already shows. It never adds approvals.
- With hands-free **off** (the default), "approve" presses the key only while a prompt is on screen in herdr.
- Risky commands (`rm`, `git push`, `sudo`, deploy, delete, …) need **"yes, approve"**. You can change the patterns with
  `control.risky_patterns`.
- "Tell everyone" and "stop" always ask "yes or no" first.
- Every voice action is logged in `~/.local/state/claude-voice-kit/audit.log`.

## Hands-free mode
Toggle with **⌃⌥H** or say "hands free on".
- The microphone listens for **"hey Claude, …"**, and everything is transcribed locally. Saying just "hey Claude" makes the
  next phrase the command.
- Permission prompts are **asked out loud**. The agent waits 20 s for "approve" or "deny"; with no answer, nothing is
  decided and the normal prompt appears.
- Saying **"stop"** while the kit is talking interrupts it.

## Listen only
Only want to hear Claude? Turn on **Listen only (microphone off)** in the menu bar menu, or run
`voicekit listen-only on`. Claude still speaks replies and alerts, and the keys that read aloud still work. Push-to-talk
(Right ⌘), hands-free and "hey Claude", and spoken approvals are off, so the microphone is never used.
Hands-free is greyed out in the menu until you turn listen only off again (`voicekit listen-only off`). The setting is
kept across restarts.

## When other audio is playing
If another app is audibly playing sound or using the microphone (music, a video, a call, dictation), automatic messages
(briefings, alerts, plan summaries, approval questions) are **not spoken**. Nothing pops up to interrupt you: the HUD
briefly says "Message held", and the **menu bar icon** shows how many are waiting. Click it to see each one:
- **Play:** speak it now.
- **Approve / Deny** (or **Approve plan / Keep planning**): answers the waiting prompt directly.
- **Dismiss:** removes it. Messages stay for 30 minutes; **⌃⌥P** plays them all.

To also get a macOS notification with buttons, set `"ui": {"held": "notification"}` in
`~/.config/claude-voice-kit/config.json`.

Anything you ask for yourself (⌃⌥F, ⌃⌥K, replay, replies to voice commands) always plays.

- **Only real sound counts.** Many apps keep a silent audio channel open (a Discord tab in Safari, dictation apps).
  A quick volume check (0.25 s) ignores those. It needs the **System Audio Recording** permission, which the installer
  asks for once; it only measures volume and records nothing.
- `kokoro --audio-check` shows which apps count as "using audio" right now, and which are open but silent.
- To always ignore an app's output, add it to `ignore_output_processes` in `~/.config/kokoro-voice/config.json`; its
  microphone use still counts.
- To always speak, set `"when_other_audio": "play"`.

## Which terminals
| | herdr | Rex | any other terminal |
|---|---|---|---|
| Briefings, alerts, plan summaries | ✅ | ✅ | ✅ |
| Says the tab's name ("In docs. …") | ✅ | ✅ | — (says the folder name) |
| Status ("what's happening") | ✅ | ✅ | ✅ |
| Hands-free approvals | ✅ | ✅ | ✅ |
| Approve an on-screen prompt with hands-free off | ✅ | — | — |
| Send instructions ("tell api to …") | ✅ | same as other terminals | ✅ when started with `claude-voice`¹, otherwise pasted into the front window |
| Switch, stop, start agents, leader | ✅ | basic | basic (brings the window forward) |

**Rex tab names:** a tab you renamed is spoken by its name. Otherwise the kit uses the title Claude Code gives the
conversation, which Rex shows on the tab. It's checked on every prompt and reply, so it follows the title as it changes.
A title set by something else in the pane, such as the shell, is never used.

¹ `claude-voice` is `claude` plus a local voice channel. It uses Claude Code *Channels*, a research preview, so Claude
Code asks you to confirm "local development" at each launch.

## Dictation
The kit is for talking *to agents*. For dictating text, use [Handy](https://handy.computer) (free, open source); it
uses the same Parakeet model, which the kit reuses, so nothing is downloaded twice. macOS Dictation also works.

## Command-line tools
| Command | Purpose |
|---|---|
| `voicekit start` · `stop` | start the kit (voice service on, Claude voice unmuted), or stop it completely (voice muted, voice service stopped and disabled, microphone closed) |
| `voicekit listen-only on` · `off` | Claude speaks, the microphone is never used (no argument shows it) |
| `voicekit doctor` · `status` · `paths` · `install` · `uninstall` | check, inspect, install, remove |
| `voicekit keys` · `keys set <action> <keys>` · `keys off <action>` · `keys reset` | list or change keyboard shortcuts |
| `voicectl "<command>"` · `voicectl agents` · `voicectl handsfree on\|off` | voice commands from the keyboard |
| `cvoice on\|off\|full\|replay\|stop\|alerts` | Claude voice controls |
| `kokoro "text"` · `-f file.md` · `--voices` · `--set-voice` · `--set-speed` · `--held` · `--audio-check` | text-to-speech |
| `listen-voice -f speech.wav` · `--record 5` · `--wake on\|off` | speech-to-text |
| `claude-voice` | start Claude Code with the voice channel |

## Settings
| File | What you can change |
|---|---|
| `~/.config/claude-voice-kit/config.json` | push-to-talk key and delay, which alerts are spoken, summary model, approval timeout, risky patterns, confirmations, per-agent voices (`agent_voices`), AI router, wake words, on-screen UI (`ui`: `hud`, `menubar`) |
| `~/.config/kokoro-voice/config.json` | voice, speed, idle timers, behaviour when other audio is playing, ignored apps |
| `~/.config/listen-voice/config.json` | speech model, microphone, vocabulary and corrections ("harder" → "herdr"), wake phrases |

### On screen
- **HUD:** a small dark pop-up near the bottom of the screen. Its colour shows the state: red = listening,
  amber = working, green = done, orange = problem, blue = info. It floats above every app, clicks pass
  through it, and it fades away by itself.

  <img src="images/hud-listening.png" width="334" alt="Listening…"> <img src="images/hud-done.png" width="310" alt="Sent to api">
- **Menu bar icon:** sound bars (crossed out when Claude's voice is off), a dot when hands-free is on, and the
  number of held messages. Click it for voice on/off, hands-free, each held message (Play, Approve / Deny, Dismiss),
  replay, stop, **Voice** (pick any Kokoro voice; you hear a short sample), **Speed**, and **Keyboard shortcuts**
  (choose one to change it). **Quit Claude voice kit** (⌘Q while the menu is open) turns everything off, the same as
  `voicekit stop`: speech stops, **Claude voice** is muted, the voice service is stopped and disabled (so Claude Code's
  hooks can't start it again, and it doesn't start at login), the hands-free microphone closes and Hammerspoon quits.
  `voicekit start` turns it all back on.

  <img src="images/menu.png" width="432" alt="The menu bar menu"> <img src="images/menu-shortcuts.png" width="320" alt="Keyboard shortcuts submenu">
- **MacBook notch:** macOS hides menu bar icons that don't fit beside the notch, leftmost first. The first time, the kit
  places its icon directly left of the system icons (battery, Wi-Fi, Control Centre, clock), and hides Hammerspoon's own icon to save space
  (`"ui": {"hammerspoon_icon": true}` shows it again). To move the icon, hold ⌘ and drag it; your position is kept.
- To turn either off, set `"ui": {"hud": false}` (back to Hammerspoon's plain alert box) or
  `"ui": {"menubar": false}` in `~/.config/claude-voice-kit/config.json`, then reload Hammerspoon.

`voicekit paths` lists every file the kit uses. Settings live outside the project folder, so updating never touches them.

## Resource use
Measured on an M-series Mac:

| State | Memory | CPU |
|---|---|---|
| Just used | ~0.9 GB | ~0% (bursts while speaking or transcribing) |
| After 10 quiet minutes | ~0.4 GB (models unloaded) | ~0% |
| After 20 quiet minutes | ~65 MB (only Hammerspoon; the services restart on demand) | ~0% |

| Action | Time |
|---|---|
| Hooks per Claude event | 0.1–0.3 s (the summary runs in the background) |
| Spoken summary after a reply | about 3 s (Haiku) plus about 0.5 s until speech starts |
| Release Right ⌘ → transcript | about 0.1–0.5 s |
| First speech after a quiet spell | +1.5 s (model reload) or +4–5 s (service restart) |

## Troubleshooting
| Problem | Fix |
|---|---|
| Something isn't working | `voicekit doctor`: it names each failing part and how to fix it |
| Hotkeys don't respond | Allow Hammerspoon in Accessibility, then open Hammerspoon → Reload Config |
| No briefing after a reply | Restart that Claude session. Then run `cvoice status`: Claude's voice may be muted (⌃⌥V) |
| Messages never play | `kokoro --audio-check`. If it says the volume check is off, run `voicekit install` and allow System Audio Recording |
| Right ⌘ shows "Didn't catch that" | Allow Hammerspoon to use the microphone (Privacy & Security → Microphone) |
| A hook shows an error in Claude Code | `voicekit doctor` flags hooks pointing at missing files; `voicekit install` repairs them |
| Logs | `~/.local/state/kokoro-voice/voiced.log` · `~/.local/state/listen-voice/listend.log` · `~/.local/state/claude-voice-kit/audit.log` |

## Uninstall
```sh
~/.claude-voice-kit/uninstall.sh            # removes hooks, services, commands and hotkeys (keeps settings)
~/.claude-voice-kit/uninstall.sh --purge    # also deletes settings, saved replies and the voice model
```
Then delete the folder. Hammerspoon, uv and Handy stay installed; remove them with Homebrew if you like. Uninstall
removes only this kit's hooks and leaves hooks from other tools alone.
