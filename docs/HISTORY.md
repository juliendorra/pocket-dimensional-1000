# Branches and design decisions

GitHub has one published branch, `main`. This page tracks where the work from the development branches went. Branch names describe the original task. A later commit on the same branch may have covered other work.

| Development branch | What we kept | Disposition |
| --- | --- | --- |
| `silhouette-names` | [Shape-based names](https://github.com/juliendorra/pocket-dimensional-1000/commit/97fc2dd) and [character nicknames](https://github.com/juliendorra/pocket-dimensional-1000/commit/c3c688c) | Retired after checking that the tip was already an ancestor of public main. Stable species IDs survived the changes. |
| `field-names` | The naming work reached main. A later, separate investigation of factory settings and startup was preserved in the engineering history. | Retired after confirming the remaining work had another copy in Git. |
| `private-recovery` | Startup experiments, physical observations, firmware tests and the engineering log | The [reusable source and tests](../camera/vision211646/recovery/permanent/README.md) were integrated into main as a clean snapshot. The original audit history remains offline. |
| Local `main` | Two offline comparison and menu-decoding commits were preserved in the engineering history. | Realigned with GitHub main after preserving both commits. |

## Paths we stopped pursuing

- **Remembering the last dozen places.** Recognition depended on which locations were still in the cache. The [scene experiments](../lab/recognition/README.md) led to a game that derives the encounter from the current view. The comparison tools remain useful for benchmarks.
- **Moving the target with buttons.** Players naturally turn the camera to frame a subject. The target stays fixed. The early [survey prototype](../camera/vision211646/README.md) documents the previous controls.
- **Using arbitrary object labels for every species.** The field register now emphasizes nicknames and visible anatomy. Earlier names remain in the history so earlier prints can be understood.
- **Assuming an all-FF flash sector is spare.** The [factory resource map](../camera/vision211646/FLASH.md) shows that the twelve candidates before settings encode white pixels.
- **Treating a shorter or longer initial copy as a way to gain storage.** The copy length controls the bytes present in RAM at startup. The physical flash capacity stays fixed. We retained the original 497 KiB baseline.

The [development log](../DEVLOG.md) preserves the chronology. The [documentation index](README.md) points to the current references.
