# Audio Watermarking Test System

A Python-based application for testing and comparing digital audio
watermarking algorithms under various signal distortions.

The system integrates three neural network-based algorithms and one
classical digital signal processing (DSP) method within a common
experimental framework. It supports watermark embedding, detection,
audio quality assessment and robustness evaluation.

Developed as part of an engineering thesis at Poznan University of Technology.

## Key features

- Integration of four audio watermarking algorithms.
- Configurable sequence of audio distortions.
- Watermark detection before and after signal distortion.
- Automatic bit error rate (BER) calculation.
- Audio quality and intelligibility assessment.
- WAV file upload and microphone recording.
- Interactive web interface built with Streamlit.
- Standalone Python engine for automated experiments.
- Isolated Conda environments for neural network models.

## Authors

Maksymilian Szwejkowski and Michał Bagiński (https://github.com/Michal1004)


## Supported algorithms

| Algorithm | Message length | Implementation |
| --- | ---: | --- |
| [AudioSeal](https://github.com/facebookresearch/audioseal) | 16 bits | Neural network |
| [WavMark](https://github.com/wavmark/wavmark) | 16 bits | Neural network |
| [SilentCipher](https://github.com/sony/silentcipher) | 40 bits | Neural network |
| [audiowmark](https://github.com/swesterfeld/audiowmark) | 128 bits | Patchwork-based signal processing |

## Audio processing

The system allows multiple signal distortions to be combined
and applied in a user-defined order.

| Distortion | Available parameters |
| --- | --- |
| Additive Gaussian noise | Noise amplitude |
| Audio compression | MP3, AAC, OGG |
| Filtering | Low-pass, high-pass, band-pass, band-stop |
| Volume adjustment | Amplitude scaling factor |
| Cropping | Start and end time |

## Evaluation metrics

| Metric | Description |
| --- | --- |
| BER | Bit Error Rate |
| SNR | Signal-to-Noise Ratio |
| SI-SNR | Scale-Invariant Signal-to-Noise Ratio |
| PESQ | Perceptual Evaluation of Speech Quality |
| STOI | Short-Time Objective Intelligibility |
| ViSQOL | Virtual Speech Quality Objective Listener |

BER is calculated before and after applying distortions.
Audio quality metrics compare the watermarked recording with
its distorted version when the signals are suitable for comparison.

## Installation

The setup has been tested on Ubuntu 24.04 LTS (x86-64), both in VirtualBox and under WSL2 on Windows 11. All four algorithms passed embedding and detection tests without distortions (BER = 0). A dedicated GPU is not required. Internet access is needed for installation and the initial download of model weights.

### 1. Set up Ubuntu (Windows users only)

Open PowerShell as administrator and run:

```powershell
wsl --install -d Ubuntu-24.04
```

Restart Windows if prompted. Open Ubuntu and create a Linux username and password when requested. To check the WSL version and launch Ubuntu from PowerShell:

```powershell
wsl --list --verbose
wsl -d Ubuntu-24.04
```

Ubuntu should use WSL version 2. See the [official WSL installation guide](https://learn.microsoft.com/en-us/windows/wsl/install) if necessary.

All remaining commands must be run in the Ubuntu terminal. Keep the project in the Linux home directory (`~`), rather than under `/mnt/c/`.

### 2. Install system dependencies and Conda

```bash
sudo apt update
sudo apt install -y \
  git wget curl build-essential ffmpeg \
  autoconf automake libtool autoconf-archive pkg-config gettext \
  libfftw3-dev libsndfile1-dev libgcrypt20-dev \
  libzita-resampler-dev libmpg123-dev
```

System-wide FFmpeg makes it available to the workers as well as the application. The remaining build dependencies are needed for audiowmark and Python packages that require compilation.

If Conda is not already installed, download [Miniconda for Linux x86-64](https://docs.conda.io/projects/conda/en/stable/user-guide/install/linux.html):

```bash
cd ~
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh
```

Review and accept the license terms, keep the default installation path, and allow the installer to initialize Conda. Then run:

```bash
source ~/.bashrc
conda --version
```

### 3. Clone the repository

```bash
cd ~
git clone https://github.com/MaksSzwejkowski/watermark_project.git
cd watermark_project
```

### 4. Create the Conda environments

From the project directory:

```bash
conda env create -f environments/app.yml
conda env create -f environments/audioseal.yml
conda env create -f environments/wavmark.yml
conda env create -f environments/silentcipher.yml
conda env list
```

These files create `wm-app`, `wm-audioseal`, `wm-wavmark`, and `wm-silentcipher`, with the required Python versions and CPU builds of PyTorch. Separate environments avoid dependency conflicts between algorithms.

### 5. Build and install audiowmark

Unlike the neural algorithms, audiowmark is a standalone C++ executable and must be installed separately. Build it from the [upstream repository](https://github.com/swesterfeld/audiowmark):

```bash
cd ~
git clone https://github.com/swesterfeld/audiowmark.git
cd audiowmark
./autogen.sh
make
sudo make install
command -v audiowmark
audiowmark --version
```

The standard installation places the executable in `/usr/local/bin/audiowmark`. The worker finds it through `PATH`. For a custom location, set `AUDIOWMARK_BIN` to the executable's absolute path before starting the application.

### 6. Run the application

```bash
cd ~/watermark_project
conda activate wm-app
streamlit run app.py
```

If Streamlit asks for an email address on first launch, leave it blank and press Enter. Open [http://localhost:8501](http://localhost:8501) in your browser. On Windows, use your regular Windows browser. Keep the terminal running while using the application.

## Usage

1. Upload a WAV file or record audio using a microphone.
2. Select a watermarking algorithm.
3. Optionally configure a sequence of distortions, such as noise, filtering, volume adjustment, trimming or compression (MP3, AAC, OGG).
4. Click **Uruchom przetwarzanie** to run the test.
5. Inspect the recovered message and BER, and listen to the processed recordings.

Start with a test without distortions. Model weights may be downloaded on first use. Output recordings are stored in separate subdirectories under `wyniki/`, which is excluded from version control.

## Project structure

```text
watermark_project/
├── app.py                  # Streamlit interface
├── engine.py               # Watermarking test workflow
├── app_configs.py          # Distortion pipeline
├── audio_manipulation.py   # Audio processing
├── compression.py          # Audio compression
├── evaluation_metrics.py   # Audio evaluation functions
├── adapters/               # Algorithm adapters and workers
├── environments/           # Conda environment definitions
└── README.md
```

The engine can also be used without Streamlit. With `test.wav` in the project directory and `wm-app` active:

```bash
python -c 'from engine import run_test; print(run_test("test.wav", "audioseal", output_dir="wyniki")["BER"])'
```

## Testing

The repository includes integration tests for all four watermarking
algorithms. Each test verifies message embedding and recovery using
the included `test.wav` recording.

Activate the main application environment and run:

```bash
conda activate wm-app

python test_audioseal_integration.py
python test_wavmark_integration.py
python test_silentcipher_integration.py
python test_audiowmark_integration.py
```

The corresponding algorithm environments and external dependencies
must be installed before running the tests.

## Troubleshooting

- **Conda or environment not found:** run `source ~/.bashrc` and `conda env list`. Check that all four `wm-*` environments exist.
- **FFmpeg not found:** run `ffmpeg -version`. If needed, install it with `sudo apt install -y ffmpeg`.
- **audiowmark not found:** run `command -v audiowmark` or set `AUDIOWMARK_BIN` to the installed binary.
- **Streamlit not reachable:** check that the server has started and that the terminal is still open.

### AudioSeal: JSONDecodeError on first use

On a fresh installation, a JSON parsing error was observed during the first AudioSeal embedding attempt. The worker's output may contain additional messages during model initialization or download, although the exact cause has not been confirmed. Running the worker directly and retrying the test resolved the issue in the tested WSL2 setup.

To reproduce the diagnostic test, run the following from the project directory using the included `test.wav` recording (or substitute its path):

```bash
tmp_dir=$(mktemp -d)
conda run -n wm-audioseal python adapters/audioseal_worker.py embed \
  --input test.wav --output "$tmp_dir/marked.wav" --bits 0101010101010101
conda run -n wm-audioseal python adapters/audioseal_worker.py detect \
  --input "$tmp_dir/marked.wav"
```

If both commands succeed, retry the test in Streamlit. If the error persists, inspect the worker's stdout and stderr separately. Deprecation warnings alone do not indicate a failed test.
