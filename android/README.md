# HAL Android prototype
Install Termux from F-Droid or its official GitHub releases. In Termux run:
```sh
pkg install curl
curl -fL https://raw.githubusercontent.com/mfaison84-hal/Hal-ai/conversational-engine-v1/android/start.sh -o hal-start.sh
bash hal-start.sh
```
Keep Termux running. Open http://127.0.0.1:8080 in your Android browser for llama-server's chat interface. Initial compilation and model download require internet, storage and time. Subsequent inference is local. This launcher is untested on physical Android hardware. It does not yet integrate Mike VRM, durable HAL memory or offline voice. Android may suspend background processes. No public server or paid API is used.
