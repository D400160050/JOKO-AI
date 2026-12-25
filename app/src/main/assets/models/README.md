# JOKO-CHAN GLB asset

The Filament preview checks these locations in order:

1. App-private storage after the user imports a GLB with the **Pilih GLB v82** button.
2. Bundled asset path: `app/src/main/assets/models/joko-chan-v82-face-frame-hugging.glb`.

The v82 model is not checked into this repository yet. To bundle it in a future commit, place the approved GLB beside this README and keep the exact filename above. Until then, import the model from device storage in the preview screen.

The app copies an imported file into its private files directory. It accepts GLB files up to 80 MB and checks the GLB magic header before passing the buffer to Filament.
