# Loka OS 1.0 (Noble Edition) — PA2 Kelompok 5

Distribusi Linux kustom berbasis **Ubuntu 24.04.1 LTS (XFCE 4.18)** dengan konsep antarmuka **Liquid Glass** (nuansa biru es dan putih mutiara yang ringan, bersih, dan modern).

## Fitur & Kustomisasi Utama
- **Identitas Sistem & Bootloader:** Branding penuh **Loka OS 1.0** pada GRUB menu, Plymouth *boot splash* (`loka-liquid-glass`), serta metadata sistem (`/etc/os-release`, `lsb_release`).
- **Custom Login Screen:** Tema LightDM GTK Greeter bergaya *Liquid Glass* dengan avatar dan wallpaper resmi Loka OS.
- **Desktop & Tema Liquid Glass:** Custom GTK3 theme (`Loka-Liquid-Glass`), dekorasi jendela `xfwm4`, paket ikon (`Loka-Liquid-Icons`), Top Panel XFCE, serta Plank Dock transparan.
- **Utilitas Bawaan:**
  - `lokafetch`: CLI system info dengan logo ASCII Loka OS.
  - `loka-about`: Aplikasi GUI *Tentang Loka OS* berbasis Python GTK3.
  - `loka-monitor`: Widget monitoring *real-time* (CPU, RAM, Swap, Storage, Network) transparan di desktop.

## Struktur Direktori
- `assets/` — Logo vektor/PNG, wallpaper, tema GTK/XFWM4, dan tema ikon.
- `customization/` — Konfigurasi `boot/` (GRUB, Plymouth, OS release), `login/` (LightDM), dan `desktop/`.
- `scripts/` — Skrip aplikasi `lokafetch`, `loka-about`, dan `loka-monitor`.
