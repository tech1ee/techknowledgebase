---
title: "Design References: вендоренный кеш дизайн-спеков"
created: 2026-04-09
modified: 2026-07-25
type: reference
status: published
area: craft
tags:
  - type/reference
  - vendored
---

# DESIGN.md Reference Library

> [!info] Это не знание базы, а вендоренный кеш. Не редактировать вручную.
> 16 файлов `<brand>/DESIGN.md` **сгенерированы машинно** из публичных сайтов компаний через `npx getdesign@latest` и перезаписываются целиком при следующем прогоне `update.sh` — любая ручная правка будет потеряна.
>
> - **Происхождение:** `bash 500-craft/design-references/update.sh`
> - **Последняя генерация:** 2026-04-09
> - **Почему по-английски и без frontmatter:** файлы не пишутся вручную, а приходят из генератора as-is. Приводить их к стандарту базы бессмысленно — следующий прогон всё откатит.
> - **Что это содержательно:** извлечённые из чужих сайтов визуальные спеки (цвета, типографика, компоненты). Материал для насмотренности и для промптов агентам, а не собственные выводы.
>
> Устарело или нужен новый бренд — прогнать `update.sh` и обновить дату выше, а не править файлы.

Каждый файл содержит 9 секций: Visual Theme, Colors, Typography, Components, Layout, Elevation, Do's/Don'ts, Responsive, Agent Prompts.

## Available References

| Brand | Best For | Size |
|-------|----------|------|
| airbnb | Travel marketplace, warm coral, photography-driven | 14KB |
| apple | Premium consumer, white space, SF Pro, cinematic | 20KB |
| claude | AI assistant, warm terracotta, clean editorial | 20KB |
| cursor | AI code editor, sleek dark, gradient accents | 19KB |
| figma | Collaborative tools, vibrant multi-color, playful | 12KB |
| framer | Website builder, bold black/blue, motion-first | 18KB |
| linear.app | Dark mode, keyboard-first, dense UI, indigo accent | 22KB |
| notion | Warm minimalism, content editing, sidebars | 18KB |
| raycast | Productivity launcher, dark chrome, gradient accents | 18KB |
| spotify | Music streaming, vibrant green on dark, bold type | 13KB |
| stripe | Payment UI, purple gradients, weight-300 elegance | 20KB |
| supabase | Open-source Firebase, dark emerald, code-first | 15KB |
| superhuman | Fast email, premium dark, keyboard-first, purple glow | 19KB |
| tesla | Electric automotive, radical subtraction, near-zero UI | 22KB |
| uber | Mobility, bold black/white, tight type, urban energy | 19KB |
| vercel | Frontend deployment, black/white precision, Geist font | 19KB |

## Usage

```
Read 500-craft/design-references/<brand>/DESIGN.md
```

## Add New Brand

```bash
cd 500-craft/design-references
npx getdesign@latest add <brand> --out ./<brand>/DESIGN.md
```

## List All Available Brands

```bash
npx getdesign@latest list
```

## Update All

```bash
bash 500-craft/design-references/update.sh
```
