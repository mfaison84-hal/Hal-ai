#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
cd "$HOME"
pkg install -y git cmake clang make curl python
if [ ! -d llama.cpp ]; then git clone --depth 1 https://github.com/ggml-org/llama.cpp.git; fi
cmake -S llama.cpp -B llama.cpp/build -DGGML_OPENMP=OFF -DLLAMA_BUILD_TESTS=OFF
cmake --build llama.cpp/build --target llama-server -j2
mkdir -p "$HOME/hal-models"
MODEL="$HOME/hal-models/qwen2.5-1.5b-instruct-q4_k_m.gguf"
if [ ! -s "$MODEL" ]; then
 curl -fL --retry 3 -o "$MODEL.part" https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf
 mv "$MODEL.part" "$MODEL"
fi
exec "$HOME/llama.cpp/build/bin/llama-server" -m "$MODEL" --host 127.0.0.1 --port 8080 -c 2048 -t 4
