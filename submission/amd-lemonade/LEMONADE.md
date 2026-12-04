# Reproduce local Lemonade inference

The comparison uses Lemonade Server 2026.49.0, its llama.cpp backend b12633, and instruction-tuned Gemma 3 1B in Q4_K_M. This is the same checkpoint family and quantization as the repository's historical CPU benchmark. The experiment pins the artifact by SHA-256.

| Artifact | Value |
| --- | --- |
| Lemonade Ubuntu 24.04 amd64 package | `2026.49.0~24.04` |
| Lemonade endpoint | `http://127.0.0.1:13305/v1/chat/completions` |
| Benchmark model ID | `user.CortexZero-Gemma` |
| Registry checkpoint | `ggml-org/gemma-3-1b-it-GGUF:Q4_K_M` |
| Hugging Face revision | `f9c28bcd85737ffc5aef028638d3341d49869c27` |
| GGUF SHA-256 | `8ccc5cd1f1b3602548715ae25a66ed73fd5dc68a210412eea643eb20eb75a135` |
| GGUF file bytes | 806,058,240 |
| Local CPU | AMD Ryzen AI 7 350, 8 cores and 16 threads |
| Local accelerator | AMD Radeon 860M, gfx1152, integrated |
| Local OS | Ubuntu 24.04.5 LTS x86_64 |

[Lemonade release](https://github.com/lemonade-sdk/lemonade/releases/tag/v2026.49.0) · [Ubuntu package archive](https://launchpad.net/~lemonade-team/+archive/ubuntu/stable) · [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases/tag/b12633) · [Pinned Gemma artifact](https://huggingface.co/ggml-org/gemma-3-1b-it-GGUF/blob/f9c28bcd85737ffc5aef028638d3341d49869c27/gemma-3-1b-it-Q4_K_M.gguf) · [Gemma terms](https://ai.google.dev/gemma/terms)

## Ubuntu 24.04 installation

```sh
sudo add-apt-repository -y ppa:lemonade-team/stable
sudo apt-get install -y lemonade-server=2026.49.0~24.04
lemonade --version
lemonade status --json
lemonade backends install llamacpp:cpu
lemonade pull user.CortexZero-Gemma \
  --checkpoint main ggml-org/gemma-3-1b-it-GGUF:Q4_K_M --recipe llamacpp
lemonade load user.CortexZero-Gemma --llamacpp cpu
curl -fsS http://127.0.0.1:13305/v1/models/user.CortexZero-Gemma
curl -fsS http://127.0.0.1:13305/v1/health
```

Check the SHA-256 of the downloaded Gemma file before running benchmarks. Lemonade reports the model storage path under `model_storage.path` at `/v1/system-info`. Use the file matching the model's Hugging Face revision in that directory.

```sh
sha256sum /path/to/gemma-3-1b-it-Q4_K_M.gguf
```

The measured machine used the official package extracted into a temporary directory. The daemon ran as the current user on loopback with a private cache and configuration. The recorded hashes cover the server and dependency packages, plus the upstream CPU and Vulkan backend archives. [Runtime hashes](evidence/lemonade/runtime-artifacts.sha256) · [Lemonade CLI](https://lemonade-server.ai/docs/guide/cli/) · [OpenAI-compatible API](https://lemonade-server.ai/docs/api/openai/)

## Cortex Zero integration check

From the repository's Python environment, with the server and CPU model already running, run the real-network tests.

```sh
CZ_TEST_LEMONADE_URL=http://127.0.0.1:13305 \
CZ_TEST_LEMONADE_MODEL=user.CortexZero-Gemma \
python -m pytest -q tests/test_lemonade.py
```

The client submits a single chat request with the offered bucket IDs and the control choices `ask` and `none`, a JSON enum schema, temperature 0, seed 42, and a 32-token limit. It validates the returned object independently. Malformed responses, out-of-enum values, and transient HTTP failures return an explicit model failure. Subsequent requests can resume once the backend is healthy. The semantic router and the execution policy retain authority over scope and actions.

With the AMD CPU endpoint configured, the test file passed 21 tests, including two live integration tests. The raw smoke recorded four structurally valid completions and three correct routes. Gemma misclassified an unrelated cooking question when queried directly with network choices. The client recorded an HTTP 404 for an unknown model, a timeout on a one-microsecond request, and a valid response on its next request. The CPU loader reported eight inference threads and a 32,768-token context. [CPU smoke and recovery](evidence/lemonade/cpu-smoke.json) · [CPU loader evidence](evidence/lemonade/cpu-loader.log)

On a separate local daemon, a truncated 16 MiB GGUF fixture produced an actual model load failure. The client received HTTP 500 and returned no routing choice. The same daemon then loaded the verified Gemma file and returned a valid DNS choice. [Model load recovery](evidence/lemonade/model-load-recovery.json) · [Model load error log](evidence/lemonade/model-load-error.log)

## Other model families and hardware

For reproducible Gemma Vulkan testing with the same artifact, unload the CPU instance after measuring the CPU comparison, then install and select the Vulkan backend. Check `/v1/health` and the server log for the actual offload device. [Lemonade llama.cpp backends](https://lemonade-server.ai/docs/guide/configuration/llamacpp/)

```sh
lemonade unload user.CortexZero-Gemma
lemonade backends install llamacpp:vulkan
lemonade load user.CortexZero-Gemma --llamacpp vulkan --llamacpp-device Vulkan0 \
  --llamacpp-args='--verbosity 4'
```

The Vulkan smoke used the same verified Gemma file on the AMD Radeon 860M with Mesa RADV 25.2.8. The loader reported **27 of 27 layers offloaded** to `Vulkan0`. All four smoke replies satisfied the schema. Three matched their expected routing choice, with the same unrelated cooking case misclassified. The focused test file also passed all 21 tests with the Vulkan endpoint configured. The memory evidence contains a single sample of process RSS and integrated GPU allocation counters. [Vulkan smoke](evidence/lemonade/vulkan-smoke.json) · [GPU offload log](evidence/lemonade/vulkan-loader.log) · [GPU memory sample](evidence/lemonade/vulkan-memory-snapshot.json)

CUDA was unavailable because the desktop has no NVIDIA GPU. Lemonade recognized the AMD iGPU as a potential ROCm device. The test account lacked read and write access to `/dev/kfd`, so ROCm inference remains unverified. [Backend detection and device permissions](evidence/lemonade/backend-detection.json)

The release also inventories stock LFM2.5-1.2B and Llama 3.2 1B Instruct and the repository's published fine-tuned variants. Their GGUF headers identify the architectures and embedded chat templates. Each checkpoint carries its own terms. Lemonade's `extra_models_dir` can import the repository's verified GGUFs directly. The `cz model get` command registers them in Ollama. [GGUF header inspection](evidence/lemonade/gguf-headers.json) · [Liquid GGUF and terms](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF) · [Meta upstream model and terms](https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct) · [Cortex Zero router release](https://github.com/TheRealBrofessor/cortexzero-engine/releases/tag/v0.1.0) · [Lemonade custom models](https://lemonade-server.ai/docs/guide/configuration/custom-models/#imported-models-extra_models_dir)
