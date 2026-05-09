# Logo SVG guide — theme-controlled airplane (dark/light)

Follow these steps to use an SVG logo in React with the airplane color toggling by theme.

---

## Step 1: Convert your PNG logo to SVG

You need a vector version of the logo so we can control the airplane color separately.

**Options:**

- **Figma:** Import PNG → select layer → right‑click → **Outline stroke** (if it’s stroke) or use **Vectorize** (e.g. via plugin) to get paths. Export as SVG.
- **Illustrator:** **Object → Image Trace** (e.g. “Black and White Logo”) → **Expand**. Separate the airplane into its own path, then **File → Save As → SVG**.
- **Inkscape:** **Path → Trace Bitmap** → adjust threshold → **OK**. **Path → Break Apart**, then move the airplane into its own path. **Save As → Plain SVG**.
- **Online:** Use a “PNG to SVG” or “image tracer” tool, then open the SVG in any editor and ensure the airplane is a single path (or group).

**Goal:** One SVG with at least two distinct parts:

1. **Main mark** (e.g. curved line / wing) — can be one or more `<path>` with `stroke` and/or `fill`.
2. **Airplane** — a single `<path>` (or group) that we will recolor in React.

---

## Step 2: Export paths from the SVG

Open the SVG in a text editor (or Inkscape/Figma “Copy as SVG”).

- Find the **main mark** path(s): copy the `d="..."` value(s). If it uses `stroke`, note the stroke width.
- Find the **airplane** path: copy the `d="..."` (and note the `viewBox` of the SVG so we can reuse it).

Example of what you might see:

```xml
<path d="M40 160 C60 60, 140 60..." stroke="#2E7BFF" stroke-width="18"/>
<path d="M210 55 l35 20 -12 5..." fill="#000"/>
```

You’ll paste these `d` values into the React component in Step 4.

---

## Step 3: Use the React component (already in the repo)

The component lives at **`src/components/LogoMark.tsx`**.

It has:

- A **main mark** path (stroke) that uses `currentColor` / theme classes so it can follow your palette.
- An **airplane** path with `className="fill-black dark:fill-white"` so it’s black in light mode and white in dark mode.

Usage:

```tsx
import { LogoMark } from '@/components/LogoMark';

<LogoMark className="h-10 w-auto" />
<LogoMark size="lg" />   // for login hero
<LogoMark size="sm" />   // for header
```

---

## Step 4: Replace placeholder paths with your real paths

1. Open **`src/components/LogoMark.tsx`**.
2. Set the root `<svg>` **`viewBox`** to match your exported SVG (e.g. `"0 0 400 300"`).
3. **Main mark:** Replace the first `<path>`’s **`d="..."`** with your main mark path. Keep `stroke="currentColor"` (and the Tailwind class for your brand color) or use `fill="currentColor"` if it’s a fill path.
4. **Airplane:** Replace the second `<path>`’s **`d="..."`** with your airplane path. **Do not remove** `className="fill-black dark:fill-white"`.

Example after editing:

```tsx
<svg viewBox="0 0 400 300" ...>
  <path
    d="M40 160 C60 60, 140 60, 150 155 ..."
    fill="none"
    stroke="currentColor"
    strokeWidth="18"
    className="text-[#2E7BFF] dark:text-indigo-400"
  />
  <path
    d="M210 55 l35 20 -12 5 6 20 ..."
    className="fill-black dark:fill-white"
  />
</svg>
```

Save the file; the logo will update everywhere `LogoMark` is used (login, tenant app, etc.).

---

## Step 5: Where the logo is used

- **Login page:** Hero logo (large) — uses `<LogoMark size="lg" />`.
- **Tenant app header:** Default logo when no custom tenant logo — uses `<LogoMark size="sm" />`.

No need to change theme logic: Tailwind’s `dark:` (with `html.dark`) drives the airplane color.

---

## Quick checklist

- [ ] PNG converted to SVG (Figma / Illustrator / Inkscape / online).
- [ ] Airplane is a separate path (or group) in the SVG.
- [ ] `viewBox` and path `d` values copied from the SVG.
- [ ] `LogoMark.tsx` updated: correct `viewBox`, main mark `d`, airplane `d`.
- [ ] Airplane path keeps `className="fill-black dark:fill-white"`.
- [ ] Run `npm run dev` and toggle theme to confirm airplane switches color.
