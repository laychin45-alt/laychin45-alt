# LAY MYO - RESTORE GUIDE

## Project

Company: LAY MYO
Short Name: LM
Project: LM TECHNOLOGY
Programming Language: LM LANGUAGE 0.2

Architecture:
- LM Core Registry
- Multilingual Language Loader
- Myanmar Language Pack
- English Language Pack
- LM Interpreter

## 1. Android / Termux Setup

pkg update
pkg install python

## 2. Restore Project

Copy the backup archive into Termux home:

LAY_MYO_BACKUP_2026-11-30.tar.gz

Create a new folder:

mkdir -p ~/LM_RESTORE

Extract the backup:

tar -xzf ~/LAY_MYO_BACKUP_2026-11-30.tar.gz -C ~/LM_RESTORE

Enter the actual project folder:

cd ~/LM_RESTORE/tk_technology

## 3. Check Python

python --version

## 4. Check Project Files

python -m py_compile tk.py language_loader.py core/registry.py

## 5. Run English Mode

python tk.py --lang en

## 6. Run Myanmar Mode

python tk.py

## 7. Run LM Source Files

English:

python tk.py global_test_en.tk --lang en

Myanmar:

python tk.py global_test_my.tk --lang my

## 8. Computer Setup

Install Python 3 on Windows, macOS or Linux.

Extract the backup archive into a new empty folder.

Open a terminal inside the extracted tk_technology folder and run:

python -m py_compile tk.py language_loader.py core/registry.py

Then run the commands shown above.

On systems where the command is python3, use python3 instead.
On Windows, py may be used instead of python.

## Important

- Keep the original backup archive safe.
- Extract into a new empty folder.
- Do not overwrite an existing working project.
- The main project interpreter is the root-level tk.py inside tk_technology.
- The nested tk_technology folders contain older copies.
- This is an early interpreter prototype, not yet a production compiler.
- The current language packs tested are Myanmar and English.
