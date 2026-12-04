# LM LANGUAGE Package Publishing Guide

## 1. Introduction

This guide explains how to create and publish packages for LM LANGUAGE.

## 2. Package Structure

A package contains a `.tk` source file and a `lm-package.json` manifest.

## 3. Manifest Example

The manifest contains the package name, version, description and file list.

## 4. Publish a Package

Run this command from the project root:

    python lm_publish.py publish ~/my_package

## 5. Publish a New Version

Change the version in `lm-package.json` before publishing again. Existing versions cannot be overwritten.

## 6. Upload to GitHub

Review the changed registry files, stage only the intended files, commit them and push to the `main` branch.

## 7. Security

The publisher calculates SHA-256 hashes to check file integrity. A hash is not a digital signature.
