# Builds dist\JARVIS\JARVIS.exe
# Run from the project folder:
#   powershell -ExecutionPolicy Bypass -File build_app.ps1
$ErrorActionPreference = "Stop"

if (-not (Test-Path "models\classifier_np.npz") -or -not (Test-Path "models\vocab.json")) {
    Write-Host "Missing NumPy model files. In your normal .venv run:  python nlp/export_numpy.py" -ForegroundColor Red
    exit 1
}

# Separate, small environment so TensorFlow is never bundled by accident
if (-not (Test-Path ".venv-build")) { python -m venv .venv-build }
.\.venv-build\Scripts\python.exe -m pip install --upgrade pip
.\.venv-build\Scripts\python.exe -m pip install -r requirements-app.txt

.\.venv-build\Scripts\pyinstaller.exe --noconfirm --clean --onedir --console --name JARVIS `
    --add-data "models\classifier_np.npz;models" `
    --add-data "models\vocab.json;models" `
    --hidden-import pyttsx3.drivers `
    --hidden-import pyttsx3.drivers.sapi5 `
    --collect-all speech_recognition `
    --collect-submodules sympy --collect-data sympy `
    --exclude-module tensorflow --exclude-module keras `
    --exclude-module sklearn --exclude-module matplotlib `
    main.py

Write-Host ""
Write-Host "Done. Test it with:  .\dist\JARVIS\JARVIS.exe" -ForegroundColor Green
