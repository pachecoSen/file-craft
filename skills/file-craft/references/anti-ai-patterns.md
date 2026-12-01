<!-- file-craft: ignore (this file quotes the patterns it describes) -->
# Anti-AI writing patterns

Sources: Wikipedia "Signs of AI writing" (WP:AISIGNS), blader/humanizer (MIT), owner and reviewer input,
consulted 2026-12-01. A single pattern rarely gives text away; density does. The hooks catch the
mechanical ones; the rest is on you.

## Caught by the regex hooks (block on one hit unless noted)

| ID | Looks like (ES / EN) | Rewrite |
|---|---|---|
| em_dash | "rápido — y seguro" / "fast — and safe" | period, comma or parentheses |
| negative_parallelism | "No es solo una herramienta, es un cambio" / "It's not just a tool, it's a shift" | state the claim directly |
| opening_flattery | "¡Excelente pregunta!", "Tienes toda la razón" / "Great question!", "You're absolutely right" | start with the answer |
| chatbot_closer | "Espero que esto te ayude", "No dudes en preguntar" / "Hope this helps", "Let me know if you'd like" | end on the last useful fact |
| empty_announcer | "Cabe destacar", "Es importante señalar", "Profundicemos" / "It's worth noting", "Let's dive in", "delve" | delete it, say the thing |
| summary_closer | "En resumen", "En conclusión" / "In conclusion", "To sum up" at line start | end on the last concrete point |
| inflated_phrase | "en el panorama actual", "cambio de paradigma", "juega un papel crucial", "un abanico de" / "tapestry", "testament to", "game-changer", "plays a pivotal role" | a fact or a number |
| spanish_register | "qué onda", "chido", "órale", "güey", "bacán", "cachai", "mola", "fichero", "ordenador", "vosotros", "realizar la implementación de", "en el día de hoy", "a fin de cuentas" | neutral Latin American Spanish |
| inflated_word (2+ hits) | crucial, robusto, ecosistema, fundamental, potenciar, soportar / robust, seamless, pivotal, landscape, realm, leverage, foster, paramount, holistic, synergy, empower | concrete wording |
| bullet_term_spam | 3+ lines of `- **Term:** sentence` | plain sentences or a table |
| decorative_emoji | 🚀 ✨ 💡 ✅ in headings or list items | remove unless the user asked |

## Judged by Haiku on long replies, and by you everywhere

| Pattern | Looks like | Rewrite |
|---|---|---|
| forced triad | "rápido, seguro y escalable" in every paragraph | 1, 2 or 4 items; or develop one |
| moral gerund | "..., fomentando así la colaboración" / "..., ensuring a seamless experience" | cut the clause |
| colon reveal | "El resultado: X." "The problem: Y." used for drama | a normal sentence |
| uniform rhythm | every sentence 15–22 words | mix short and long |
| hedging | "depende del contexto y hay distintas perspectivas" when a recommendation was asked | pick one and say why |
| anglicism | "tiene sentido" repeated, "en este sentido", heavy passive voice | active verbs, native turns |
| warm-up sentence | first sentence of a paragraph that only announces the paragraph | delete it |

## Working method

1. Draft for content. 2. Cut the first sentence of each paragraph if it only warms up. 3. Replace every
adjective that could be a number. 4. Read the last sentence of each paragraph: if it is a moral, delete it.
5. Check rhythm by reading aloud.

Few-shot beats adjectives: when the user has written samples, imitate their paragraph length and
vocabulary rather than a described tone.

## Out of scope

Model watermarks (Anthropic states Claude marks generated content imperceptibly; detection is in private
preview, support.claude.com article 16266773) are not something this skill removes or works around.
Unicode cleanup is hygiene, not concealment.
