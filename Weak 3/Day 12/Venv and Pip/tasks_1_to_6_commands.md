# Day 12 - Task 1: Packages and Virtual Environments

Run the following commands in your terminal:

```bash
# 1. Create a new virtual environment named test_env
python -m venv test_env

# 2. Activate test_env
# Windows (Command Prompt):
test_env\Scripts\activate
# Windows (PowerShell):
.\test_env\Scripts\Activate.ps1
# Linux / macOS:
source test_env/bin/activate

# 3. Check starting package list
pip list

# 4. Install colorama
pip install colorama

# 5. Export active environment configuration to my_packages.txt
pip freeze > my_packages.txt

# 6. Deactivate the virtual environment
deactivate
```

After deactivating, delete the `test_env` folder manually (or run `rmdir /s /q test_env` on Windows CMD / `rm -rf test_env` on Linux/macOS).
