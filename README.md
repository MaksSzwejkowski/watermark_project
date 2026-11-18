# Audio Watermarking Test System

A Python application for testing and comparing audio watermarking algorithms. It embeds a binary message in an audio recording, optionally applies signal distortions, and checks whether the message can still be recovered.

The application is part of an engineering thesis project. It provides a common test workflow for algorithms with different dependencies and message lengths; it does not implement the watermarking methods themselves.

## Supported algorithms

| Algorithm | Message length | Implementation |
| --- | ---: | --- |
| [AudioSeal](https://github.com/facebookresearch/audioseal) | 16 bits | Neural network |
| [WavMark](https://github.com/wavmark/wavmark) | 16 bits | Neural network |
| [SilentCipher](https://github.com/sony/silentcipher) | 40 bits | Neural network |
| [audiowmark](https://github.com/swesterfeld/audiowmark) | 128 bits | Patchwork-based signal processing |

Each algorithm runs through an adapter and a separate worker. The workers return results to the main application as JSON. Separate Conda environments are used because the algorithms require different versions of Python and PyTorch.

## Requirements

The setup below has been tested on **Ubuntu 24.04 (x86-64, CPU-only)**. It requires:

- Git
- Miniconda or Anaconda, with `conda` available in the terminal
- An internet connection during installation and, potentially, the first model load
- Build tools and development libraries for audiowmark (see below)

A dedicated GPU is not required for the configurations provided here.

**Windows:** The recommended starting point is Ubuntu 24.04 under WSL2, followed by the Linux instructions below. This route and native Windows execution have not yet been validated end-to-end. In particular, audiowmark does not officially support native Windows builds.

## Installation

### 1. Get the source code

Clone the repository (or download and extract its ZIP archive), then open a terminal in the project root. Replace `<repository-url>` with the clone URL from GitHub:

```bash
git clone <repository-url>
cd watermark_project
```

If you downloaded a ZIP archive, open the extracted directory instead. All commands in this README assume that the current directory contains `app.py` and the `environments/` folder.

### 2. Create the Conda environments

The project uses four environment definitions in `environments/`:

```bash
conda env create -f environments/app.yml
conda env create -f environments/audioseal.yml
conda env create -f environments/wavmark.yml
conda env create -f environments/silentcipher.yml
```

This creates `wm-app`, `wm-audioseal`, `wm-wavmark`, and `wm-silentcipher`. The environment files install the required Python versions and packages, including CPU builds of PyTorch. The application environment also includes FFmpeg for audio compression.

The environments are created locally; they are not stored in the repository. Installation may take some time, particularly when downloading PyTorch.

You can check the installations with:

```bash
conda run -n wm-audioseal python -c "import audioseal, torch; print(torch.__version__)"
conda run -n wm-wavmark python -c "import wavmark, torch; print(torch.__version__)"
conda run -n wm-silentcipher python -c "import silentcipher, torch; print(torch.__version__)"
conda run -n wm-app python -c "import streamlit, soundfile, librosa; print('OK')"
```

### 3. Install audiowmark

Unlike the other algorithms, audiowmark is a standalone executable. It is not installed by the Conda environment files.

On Ubuntu, install its build dependencies and compile it from the [upstream source](https://github.com/swesterfeld/audiowmark):

```bash
sudo apt update
sudo apt install -y \
  git build-essential autoconf automake libtool autoconf-archive \
  pkg-config gettext libfftw3-dev libsndfile1-dev \
  libgcrypt20-dev libzita-resampler-dev libmpg123-dev

git clone https://github.com/swesterfeld/audiowmark.git ../audiowmark
cd ../audiowmark
./autogen.sh
make
sudo make install
cd -
```

Verify that the executable is available:

```bash
command -v audiowmark
```

A standard installation usually returns `/usr/local/bin/audiowmark`.

The worker first checks the `AUDIOWMARK_BIN` environment variable and then searches `PATH`. If necessary, point it to a custom executable:

```bash
export AUDIOWMARK_BIN=/path/to/audiowmark
```

### 4. Run the application

From the project root:

```bash
conda activate wm-app
streamlit run app.py
```

Open the local address displayed by Streamlit, typically `http://localhost:8501`.

## Using the application

1. Upload a WAV recording.
2. Select one of the four watermarking algorithms.
3. Optionally add distortion blocks. Available operations include noise, volume adjustment, filtering, cropping, and MP3/AAC/OGG compression.
4. Arrange and configure the blocks in the order in which they should be applied.
5. Select **Uruchom przetwarzanie** to run the test.

The application embeds a randomly generated binary message, applies the selected processing steps, and attempts to recover that message. It displays the original and recovered bit strings, the bit error rate (BER), and audio players for the watermarked and, when applicable, distorted recording.

Processed WAV files are written to separate subdirectories under `wyniki/`. This directory is excluded from version control.

## Project structure

```text
watermark_project/
├── app.py                  # Streamlit interface
├── engine.py               # Test workflow, detection results and BER
├── app_configs.py          # Distortion pipeline
├── audio_manipulation.py   # Noise, volume, filtering and cropping
├── compression.py          # MP3, AAC and OGG conversion
├── evaluation_metrics.py   # Audio quality/intelligibility functions
├── adapters/               # Algorithm adapters and worker scripts
├── environments/           # Conda environment definitions
└── README.md
```

The engine can also be called independently of Streamlit. For example, with `test.wav` in the project root:

```bash
python -c 'from engine import run_test; result = run_test("test.wav", "audioseal", output_dir="wyniki"); print(result["ber"])'
```

Run this command from the activated `wm-app` environment.

## Troubleshooting

**`conda: command not found`** — Install Miniconda or Anaconda and open a Conda-enabled shell. Confirm that `conda --version` works before starting Streamlit.

**`EnvironmentNameNotFound`** — Check that all four environments were created and that their names match the `wm-*` names used by the adapters. Run `conda env list` to inspect them.

**audiowmark not found** — Check `command -v audiowmark`. If the executable is installed elsewhere, set `AUDIOWMARK_BIN` before launching the application.

**FFmpeg or compression errors** — Confirm that the application was started from `wm-app` and that `ffmpeg -version` works in that environment.

**Model download errors** — Some models may need to download weights on first use. Check the network connection and the error output of the corresponding worker.

## Authors

Maksymilian Szwejkowski and Michał Bagiński
