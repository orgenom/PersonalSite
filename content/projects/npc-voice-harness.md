+++
title = "NPC Voice Harness"
summary = "Speak to NPCs out loud: a small model reads your intent, dice decide the rest."
year = 2026
updated = 2026-12-14
stack = ["Python", "llama.cpp", "Qwen3.5", "Gemma 4", "pytest"]
status = "building"
order = 45
atlas = "npc-voice-harness"
private = true
parts = [
    { name = "decider", about = "player's words to an action, or no action" },
    { name = "rules", about = "d20 checks, DCs, advantage, effects" },
    { name = "brain", about = "each NPC picks one move from its own list" },
    { name = "lines", about = "authored, generated or mixed NPC lines" },
    { name = "eval", about = "seed set, bake-off runner, teacher generation" },
]
+++

## problem

In an RPG you pick from a dialogue menu. I want to say what my character says, out loud, and have the NPCs react, without letting a language model decide whether I succeed.

## build

A text-first pipeline, one typed stage per step: speech to text, name linking, a decider that turns the sentence into one of the scene's legal actions (or "no action", or "not talking to you"), a d20 rules engine, then each NPC choosing a move and a line. Every stage is a Python protocol with implementations registered by name, so swapping one decider for another is a one-line config change. Scenes are YAML data modelled on Baldur's Gate 3 encounters; the decider's menu and the model's grammar are generated from the scene file. Nothing hooks into a real game.

## features

- Three playable scenes, 15 scripted playthroughs, 11 distinct outcomes
- The model only picks the intent; the rules engine rolls and applies effects
- NPCs act on their own: lose patience, count down, react to events
- Bake-off harness: exact match, false accepts, latency and VRAM per decider
- One-token "choice" decider that reads the answer from the model's log-probs

## result

Phase 0 and 1 are done; voice input is next. On the held-out scene, Qwen3.5 4B picks the exact right action 86% of the time at about 105 ms on a 3080 Ti, Gemma 4 E2B gets 74% at about 38 ms, and a keyword matcher with no model gets 83% in under 2 ms. The keyword number is flattering: the same person wrote the scenes and the test lines.
