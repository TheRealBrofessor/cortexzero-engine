# Model and dependency inventory

Checked December 4, 2026. The project license covers Cortex Zero source. The external runtime, weights, and optional perception components carry their own terms. See the benchmark and hardware records for models verified during the release sprint.

## Shipped source and runtime requirements

| Component | Use and version | License and authority |
| --- | --- | --- |
| Cortex Zero | Python reference engine, network and safety knowledge packs, benchmark tooling | Apache-2.0. [Repository license](../../LICENSE) |
| Python | 3.10 or newer standard-library runtime. The reproducibility record identifies the interpreter used for validation. | PSF License Agreement and included historical licenses. [Python license](https://docs.python.org/3/license.html) |
| PyYAML | Pack loading, measured with 6.0.4. The only external Python runtime dependency. | MIT. [Runtime pins](../../requirements-release.txt), [PyYAML source](https://github.com/yaml/pyyaml) |
| setuptools, pytest | Build backend and test tooling. Test validation used pytest 9.2.0. | MIT. [Build manifest](../../pyproject.toml), [Test pins](../../requirements-release-test.txt), [setuptools](https://github.com/pypa/setuptools), [pytest](https://github.com/pytest-dev/pytest) |
| iniconfig 2.3.1, pluggy 1.6.0 | Test environment dependencies | MIT. [iniconfig](https://github.com/pytest-dev/iniconfig), [pluggy](https://github.com/pytest-dev/pluggy) |
| packaging 26.4, Pygments 2.21.0 | Test environment dependencies | packaging dual-licensed Apache-2.0 or BSD-2-Clause. Pygments BSD-2-Clause. [packaging](https://github.com/pypa/packaging), [Pygments](https://github.com/pygments/pygments) |
| Lemonade Server | Local OpenAI-compatible API and GGUF model management. CPU benchmark archive used 2026.49.0. | Apache-2.0 with third-party portions and notices. [License](https://github.com/lemonade-sdk/lemonade/blob/main/LICENSE), [2026.49.0 release](https://github.com/lemonade-sdk/lemonade/releases/tag/v2026.49.0), [Archived benchmark environment](../../bench/scored/cpu-routing-v1-environment.json) |
| llama.cpp | Backend supplied by Lemonade. Device and build support are reported by the local runtime. | MIT. [License](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE), [Backend build guide](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md) |
| Ollama | Optional comparison backend in the archive and existing model downloader | MIT. [Ollama source and license](https://github.com/ollama/ollama) |
| Local networking programs | Optional OS tools for live checks and approved actions. Supported invocations and modes are defined by the runtime policy. Platform tools remain installed by the platform. | Follow the system packages and their upstream notices when redistributing a whole environment. [Command policy](../../czengine/policy.py), [Pack source](../../packs/home-network) |

## Weight artifacts

Sizes below are downloaded artifact bytes. They do not represent peak RAM or VRAM. Parameter counts are learned weight counts from the original model registries or approximate architecture class where noted. Keep the weights as separately acquired files and use the applicable license, acceptable use policy, and required notices for any redistribution.

| Model | Parameter count and artifact | Checkpoint source and terms |
| --- | --- | --- |
| Gemma 3 1B Instruct | 999,885,952 parameters. `gemma-3-1b-it-Q4_K_M.gguf`, 806,058,240 bytes. | Gemma Terms of Use. Redistribution conditions include an agreement copy, use restrictions, and a notice for distributions other than hosted services. [Base card](https://huggingface.co/google/gemma-3-1b-it), [Quantized checkpoint pinned to f9c28bc](https://huggingface.co/ggml-org/gemma-3-1b-it-GGUF/blob/f9c28bcd85737ffc5aef028638d3341d49869c27/gemma-3-1b-it-Q4_K_M.gguf), [Gemma terms](https://gemma.ai/resources/terms/) |
| Liquid LFM2.5-1.2B-Instruct | 1,170,340,608 parameters. `LFM2.5-1.2B-Instruct-Q4_K_M.gguf`, 730,895,168 bytes. | LFM Open License v1.0. Organizations with USD 10M or more annual revenue require a separate commercial license. The official GGUF card documents a Lemonade pull command. [Base card](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct), [GGUF card](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF), [Quantized checkpoint pinned to 8ed2880](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF/blob/8ed288026e23958ad9dfa92d53ed773a8eee7125/LFM2.5-1.2B-Instruct-Q4_K_M.gguf), [LFM license](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF/blob/main/LICENSE) |
| Llama 3.2 1B Instruct | 1,235,814,400 parameters in the Meta checkpoint. Meta weights require access through Hugging Face. | Llama 3.2 Community License and Acceptable Use Policy. Redistribution requires notices and Built with Llama attribution for the uses specified in the agreement. The terms include a separate license condition at over 700M monthly active users on the model release date. [Meta model card and license](https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct) |
| Cortex Zero LFM routing fine-tune | LFM2.5-1.2B base architecture. `cz-router-lfm2.5-1.2b-Q4_K_M.gguf`, 730,898,464 bytes. | LFM Open License v1.0. The existing project release provides the model license and NOTICE. [Release v0.1.0 with files](https://github.com/TheRealBrofessor/cortexzero-engine/releases/tag/v0.1.0) |
| Cortex Zero Llama routing fine-tune | Llama 3.2 1B base architecture. `Llama-3.2-1B-cz-router-Q4_K_M.gguf`, 807,694,048 bytes. | Llama 3.2 Community License and Acceptable Use Policy. Built with Llama. The existing project release provides the license, NOTICE, and acceptable use policy. [Release v0.1.0 with files](https://github.com/TheRealBrofessor/cortexzero-engine/releases/tag/v0.1.0) |

| Artifact referenced above | Registry SHA-256 |
| --- | --- |
| Gemma 3 1B Instruct Q4_K_M | `8ccc5cd1f1b3602548715ae25a66ed73fd5dc68a210412eea643eb20eb75a135` |
| LFM2.5-1.2B-Instruct Q4_K_M | `b1b3de114215d9507409a662a501a631095a479a419584e8a2ded6304b19b4f5` |
| Cortex Zero LFM routing fine-tune Q4_K_M | `6261c0d558113c56d50f12730c0e9f6810414389f08ec2dae5b783405aa6f581` |
| Cortex Zero Llama routing fine-tune Q4_K_M | `87561fdf3f6e34c3bf12b72471dc0d5eebdd986523e754c62e2dc011ff86650f` |

Hashes came from the GGUF registries and GitHub release assets. The `cz model get` metadata also records the two fine-tune digests. [Gemma artifact registry](https://huggingface.co/api/models/ggml-org/gemma-3-1b-it-GGUF/tree/main?expand=true), [LFM artifact registry](https://huggingface.co/api/models/LiquidAI/LFM2.5-1.2B-Instruct-GGUF/tree/main?expand=true), [Cortex Zero release registry](https://api.github.com/repos/TheRealBrofessor/cortexzero-engine/releases/tags/v0.1.0), [Model downloader](../../czengine/models.py)

## Evaluated design references

| Component | License | Maintenance snapshot and relevant use |
| --- | --- | --- |
| HassIL | Apache-2.0 | Public, unarchived, with a December 2026 push. YAML grammar, slots, context requirements, and exclusions. [Source](https://github.com/OHF-Voice/hassil) |
| Rhasspy NLU and Rhasspy | MIT | Both archived since October 6, 2025. Phrase graph and exported transducers for offline voice intents. [NLU source](https://github.com/rhasspy/rhasspy-nlu), [Rhasspy source](https://github.com/rhasspy/rhasspy) |
| OpenFst | Apache-2.0 | Public, unarchived, with a December 2026 push. General weighted transducer toolkit. [Source](https://github.com/google-research/openfst) |
| fastText | MIT for the library | Archived March 19, 2024. Lightweight character n-gram representation and classification. Check each weight license separately. [Source](https://github.com/facebookresearch/fastText) |
| all-MiniLM-L6-v2 | Apache-2.0 | Public and ungated. Registry last modified June 2026. 22,713,216 learned float weights for general sentence similarity. [Model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), [Registry](https://huggingface.co/api/models/sentence-transformers/all-MiniLM-L6-v2) |
| LiteParse and OCRia-nano-1 | Apache-2.0 parser code. Separate OCRia-nano-1 Model License for weights. | Public parser, active in December 2026. Public 8.1M CPU-perception weights, with commercial terms dependent on revenue, total funding, and competing use. [Parser source](https://github.com/run-llama/liteparse), [Weight card](https://huggingface.co/llamaindex/OCRia-nano-1), [Weight license](https://huggingface.co/llamaindex/OCRia-nano-1/blob/main/LICENSE) |
| Tesseract 5 and tessdata_fast | Apache-2.0 for engine and listed standard weights | Public, unarchived. CPU OCR that can preserve text coordinates and confidence in TSV or hOCR. [Source](https://github.com/tesseract-ocr/tesseract), [Weights and license](https://github.com/tesseract-ocr/tessdata_fast) |
