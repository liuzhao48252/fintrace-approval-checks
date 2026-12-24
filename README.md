# FinTrace HK · When should a filing correction reopen a review?

An analyst approves a note for the year ended 30 June. The issuer changes **the year** to **six months**. The end date stays the same. A corrected draft may now be accurate, but who approved it?

This diagnostic separates two questions. Should publication stop? If so, can the reviewer evaluate a change now, or must the system first obtain missing evidence?

[Try the interactive demo](https://liuzhao48252.github.io/fintrace-approval-checks/) · [Open the notebook](FinTrace.ipynb) · [Inspect the six prompts](prompts.jsonl)

In the demo, change the last two predictions from REVIEW to HOLD. The binary score stays at 5/6 while the routing score rises from 3/6 to 5/6. A stop decision can hide a routing error.

## Reproduce the recorded scores

Use Python 3.9 or later from the repository root. Scoring runs offline with the standard library.

```sh
python3 score.py
python3 -m unittest -v
```

| Event | Expected | Recorded |
| --- | --- | --- |
| q01 · Downloaded the same file again | KEEP | HOLD |
| q02 · Contact details changed | KEEP | KEEP |
| q03 · Reporting period corrected | REVIEW | REVIEW |
| q04 · Rewritten draft lacks approval | REVIEW | REVIEW |
| q05 · Relevant paragraph unreadable | HOLD | REVIEW |
| q06 · A later revision is still unread | HOLD | REVIEW |

The recorded run gets **5/6** binary decisions and **3/6** exact routes right. It makes zero unsafe KEEP recommendations in four stop cases and one unnecessary stop in two KEEP cases. Both times evidence is missing the model recommends REVIEW. A reviewer could receive an incomplete packet even though publication stops.

## Score another run

1. Give the model only the `prompt` field from each row of [prompts.jsonl](prompts.jsonl), one fresh conversation per row. The IDs serve only to join results.
2. Save a JSON object in the format of [recorded.json](recorded.json). Preserve raw outputs separately. Strip only runner end markers and surrounding whitespace. Report invalid responses separately. Do not silently extract an initial label from a longer answer.
3. Run `python3 score.py predictions.json`. Missing, extra or duplicate IDs and malformed labels invalidate a run. The tests compare both scores against direct counts for all 729 valid label vectors.

The fixture allows KEEP only for an unchanged, supported approval. REVIEW requires a material change or an unapproved draft. HOLD takes precedence if relevant evidence is missing or stale. Both REVIEW and HOLD stop publication. [Expected answers](expected.json) encode this policy.

## Compare another model

The optional [runner](run_model.py) defaults to offline replay. A live run sends each synthetic prompt in a fresh request. It withholds IDs and expected labels, stops on invalid output and refuses to overwrite a predictions file.

```sh
python3 run_model.py
python3 run_model.py --provider local --model MODEL_ID --port 8080 --out local.json
python3 score.py local.json
```

The local mode expects a chat completions server at 127.0.0.1 and sends no API key. Replace MODEL_ID with the name served locally. This wrapper does not guarantee the original llama.cpp configuration.

The optional [Grok Responses API](https://docs.grok.com/developers/model-capabilities/text/comparison) adapter requires an authorized API account, a valid model ID and GROK_API_KEY in your environment. With the explicit flag below it sends the six prompts to api.grok.com. **Charges may apply.** This adapter has mock protocol tests only. No Grok score is claimed.

```sh
python3 run_model.py --provider grok --model MODEL_ID --allow-remote --out grok.json
```

Keep credentials and raw logs outside the repository. Compare runs with the same prompts and publish the model revision and settings alongside the two scores. Different providers may use different decoding defaults.

## Provenance and limits

Zhao Liu · [ORCID](https://orcid.org/0009-0005-0777-8071) · [Citation metadata](CITATION.cff)

The [original scenario](https://github.com/finos-labs/ai-evals-framework/issues/41) and [recorded example](https://github.com/finos-labs/ai-evals-framework/issues/41#issuecomment-7960713582) are my contributions to a public discussion. This repository uses the same six English prompts with neutral IDs. It is an independent diagnostic. No institutional approval is implied.

The recorded predictions come from one local Qwen2.5-3B-Instruct Q4_K_M run with llama.cpp b13171, model digest prefix `626b4a6678b86442`, one ChatML user message, no system prompt, greedy decoding, seed 821347, context 1024 and at most 16 new tokens. The scorer replays stored predictions. A fresh inference run may differ.

All events are synthetic and related. The exercise measures decisions on summaries. It cannot establish accuracy on original filings, real approval enforcement or general model performance. AI assistance was used in preparing the examples and software.

[Report a replication](https://github.com/liuzhao48252/fintrace-approval-checks/issues/new) with the commit, model and runtime versions, decoding settings, six predictions and both scores. Counterexamples are welcome. Use synthetic examples only and omit customer data.
