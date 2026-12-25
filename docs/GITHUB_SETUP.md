# GitHub Repository Metadata & Manual Setup Guide

These settings live inside GitHub's web UI and **cannot** be changed purely by local files. Apply them once in your repository settings:

## 1. Repository Description
```
A Minecraft-inspired cinematic storytelling, voxel rendering and visual intelligence project.
```

## 2. Homepage URL (after enabling GitHub Pages)
```
https://graydinosaur893.github.io/Red_Poppy/
```

## 3. Topics
`minecraft`, `blender`, `voxel-engine`, `procedural-world`, `computer-graphics`, `animation`, `cinematic-rendering`, `visual-analysis`

## 4. Social Preview Image
1. Open **Settings → General → Social preview → Edit → Upload an image...**
2. Upload `docs/assets/social_preview_1280x640.png` (`1280×640`, no baked text).

## 5. Enable GitHub Pages
1. Open **Settings → Pages**.
2. Under **Build and deployment → Source**, choose **GitHub Actions**.
3. Once pushed to `main`, `.github/workflows/pages.yml` automatically deploys `docs/`.
