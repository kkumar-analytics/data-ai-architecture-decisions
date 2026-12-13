# Weak and strong lines (synthetic)

## Decision sentences

| Weak | Why | Strong |
| :--- | :--- | :--- |
| We looked at queues and batch jobs and felt queues were probably best. | Narrates the deliberation | Generate thumbnails in workers fed by a managed queue. |
| Use a queue. No batch job. No synchronous calls. | Three sentences; rejections belong under Alternatives | Generate thumbnails in workers fed by a managed queue. |
| Follow best practices for asynchronous processing. | No position | Generate thumbnails in workers fed by a managed queue. |

## Cons

| Weak | Strong |
| :--- | :--- |
| Slightly more complex. | A thumbnail can be briefly missing, so the interface needs a placeholder state. |
| Requires monitoring. | Messages that keep failing accumulate and have to be inspected. |

A strong con says what breaks, or what someone now has to do.
