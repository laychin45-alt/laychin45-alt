# LM LANGUAGE Package Installation Guide

## 1. Introduction

This guide explains how to find, install and run LM LANGUAGE packages.

## 2. Search Online Packages

Run this command from the project root:

    python lm_pm.py search

## 3. Install an Online Package

Use the package name:

    python lm_pm.py install-online publisher-test

## 4. List Installed Packages

    python lm_pm.py list

## 5. View Package Information

    python lm_pm.py info publisher-test

## 6. Run an Installed Package

    python tk.py ~/.lm/packages/publisher-test/hello.tk

## 7. Install from a Local Folder

    python lm_pm.py install ~/my_package

## 8. Remove an Installed Package

    python lm_pm.py remove publisher-test

This removes the local installed copy, not the published registry package.

## 9. Notes

Online installation uses the package registry and checks package file integrity using SHA-256 hashes.
