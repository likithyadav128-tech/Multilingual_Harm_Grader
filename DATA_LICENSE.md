# Dataset and model attribution — academic use only

This project includes a sampled, normalized and balanced adaptation of public research datasets. Raw downloads are not redistributed. The processed dataset, annotation candidate queue, and bundled trained classifier are supplied for non-commercial educational and research use, under CC BY-NC-SA 4.0 to respect MACD's conditions. See https://creativecommons.org/licenses/by-nc-sa/4.0/ . Retain attribution, indicate modifications, and use the same license when sharing adaptations of MACD. Do not use MACD-derived assets commercially.

## MACD (Hindi, Telugu, Tamil)

Vikram Gupta et al., *Multilingual Abusive Comment Detection at Scale for Indic Languages*, NeurIPS Datasets and Benchmarks, 2022. Authors from ShareChat and collaborating research institutions.
- Repository: https://github.com/ShareChatAI/MACD
- Paper: https://proceedings.neurips.cc/paper_files/paper/2022/hash/a7c4163b33286261b24c72fd3d1707c9-Abstract.html
- Supplemental licensing terms, section B.5: https://proceedings.neurips.cc/paper_files/paper/2022/file/a7c4163b33286261b24c72fd3d1707c9-Supplemental-Datasets_and_Benchmarks.pdf
- License: CC BY-NC-SA 4.0.
- Original binary label: 0 abusive, 1 non-abusive. Remapped to 1 harmful, 0 safe.

## English — Toxic Conversations Balanced

- Balanced packaging: https://huggingface.co/datasets/heegyu/toxic_conversations_balanced
- Upstream: https://huggingface.co/datasets/SetFit/toxic_conversations
- Original Civil Comments: https://huggingface.co/datasets/google/civil_comments (CC0 1.0, https://creativecommons.org/publicdomain/zero/1.0/).
- The balanced mirror does not advertise its own separate license; attribution to the upstream and repackaging sources is retained.
- Observed labels: 0 not toxic, 1 toxic. No category or severity annotations inferred.

## Modifications

The project preserves original label values and source split, normalizes whitespace/Unicode/URLs/mentions, deduplicates normalized records, stratifies an English validation split, and samples each language/class/split using seed 42. Source data can contain offensive, hostile, or distressing text and incidental personal information; keep it local and do not publish it indiscriminately. All results are for research, not deployment or diagnosis.

The downloadable source package contains original project code; third-party datasets and model assets retain their stated restrictions. Model outputs are not human labels.
