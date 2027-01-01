# Improvement log

Written by run.py. Target: each persona solves 5 or 6 of 8 words.

## Round 1: 2026-12-24 (v0 to v1)

| Persona | Predicted | Solved | Gave up |
|---|---|---|---|
| sports_fan | 5.39 | 6 | no |
| entertainment_fan | 5.1 | 5 | no |
| current_affairs_fan | 5.11 | 5 | no |

Creator changed:
- sports_fan: expects more solves overall (offset +0.00 to +0.12)
- solve odds for own-topic headline answers at directness 2: 85% to 92%
- solve odds for own-topic body answers at directness 1: 48% to 29%
- solve odds for own-topic body answers at directness 2: 60% to 47%
- solve odds for other-topic headline answers at directness 2: 60% to 74%
- solve odds for other-topic headline answers at directness 3: 72% to 81%
- solve odds for other-topic body answers at directness 2: 20% to 13%
- new lesson (from 3A, 4A, 6A): Provide specific professional titles or roles to help readers narrow down the subject matter.
- new lesson (from 1A, 3D, 7A): Include a unique, defining activity or characteristic to distinguish the subject from others in the same field.

## Round 2: 2026-12-25 (v1 to v2)

| Persona | Predicted | Solved | Gave up |
|---|---|---|---|
| sports_fan | 4.33 | 4 | yes |
| entertainment_fan | 5.43 | 4 | no |
| current_affairs_fan | 5.14 | 4 | no |

Creator changed:
- entertainment_fan: expects fewer solves overall (offset -0.02 to -0.31)
- current_affairs_fan: expects fewer solves overall (offset -0.02 to -0.25)
- solve odds for own-topic body answers at directness 2: 47% to 33%
- solve odds for own-topic body answers at directness 3: 72% to 36%
- solve odds for other-topic headline answers at directness 2: 74% to 82%
- solve odds for other-topic headline answers at directness 3: 81% to 88%
- solve odds for other-topic body answers at directness 3: 32% to 12%
- retired lesson: Provide specific professional titles or roles to help readers narrow down the subject matter.
- retired lesson: Include a unique, defining activity or characteristic to distinguish the subject from others in the same field.
- new lesson (from 3D, 7A, 8A): Avoid referencing specific media programs or niche pop culture, as these often lead to incorrect guesses or blank entries.

## Round 3: 2026-12-26 (v2 to v3)

| Persona | Predicted | Solved | Gave up |
|---|---|---|---|
| sports_fan | 5.79 | 6 | no |
| entertainment_fan | 5.36 | 5 | no |
| current_affairs_fan | 5.48 | 6 | no |

Creator changed:
- entertainment_fan: expects fewer solves overall (offset -0.31 to -0.38)
- current_affairs_fan: expects more solves overall (offset -0.25 to -0.14)
- solve odds for own-topic body answers at directness 1: 24% to 30%
- solve odds for other-topic body answers at directness 1: 3% to 10%
- retired lesson: Avoid referencing specific media programs or niche pop culture, as these often lead to incorrect guesses or blank entries.
- new lesson (from 3D, 6D): Avoid overly specific narrative details about recent events, as they can make clues inaccessible to readers outside that specific interest group.

## Round 4: 2026-12-27 (v3 to v4)

| Persona | Predicted | Solved | Gave up |
|---|---|---|---|
| sports_fan | 5.07 | 4 | yes |
| entertainment_fan | 4.68 | 4 | no |
| current_affairs_fan | 4.84 | 6 | no |

Creator changed:
- sports_fan: expects fewer solves overall (offset +0.15 to -0.07)
- entertainment_fan: expects fewer solves overall (offset -0.38 to -0.52)
- current_affairs_fan: expects more solves overall (offset -0.14 to +0.09)
- solve odds for own-topic body answers at directness 2: 35% to 41%
- solve odds for own-topic body answers at directness 3: 36% to 46%
- retired lesson: Avoid overly specific narrative details about recent events, as they can make clues inaccessible to readers outside that specific interest group.
- new lesson (from 2D, 4D, 6D): Use multiple identifiers in clues to help readers from different backgrounds bridge gaps in their knowledge.

## Round 5: 2026-12-28 (v4 to v5)

| Persona | Predicted | Solved | Gave up |
|---|---|---|---|
| sports_fan | 5.33 | 4 | no |
| entertainment_fan | 4.9 | 7 | no |
| current_affairs_fan | 5.68 | 6 | no |

Creator changed:
- sports_fan: expects fewer solves overall (offset -0.07 to -0.33)
- entertainment_fan: expects more solves overall (offset -0.52 to -0.10)
- current_affairs_fan: expects more solves overall (offset +0.09 to +0.15)
- solve odds for other-topic body answers at directness 1: 10% to 19%
- retired lesson: Use multiple identifiers in clues to help readers from different backgrounds bridge gaps in their knowledge.
- new lesson (from 1A, 5A): Provide a secondary descriptor for proper nouns to assist readers who may recognize the person but not the specific role.
