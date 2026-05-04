@echo off
chcp 65001 >nul
title 부동산 대시보드 — 실행 관리
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\manager.ps1"
