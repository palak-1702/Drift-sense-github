# Run this from the repository root in the exact environment used for the
# final benchmark. This intentionally overwrites requirements.txt with the
# complete pip freeze required by the hackathon.
python -m pip freeze | Out-File -Encoding utf8 requirements.txt
Write-Host "requirements.txt updated from the active Python environment."
