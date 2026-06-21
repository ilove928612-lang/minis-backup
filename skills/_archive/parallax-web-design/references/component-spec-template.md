# Component Spec — &lt;name&gt;

Copy this file into `docs/research/components/<name>.spec.md` and fill in every field.
Mark `N/A` only after confirming it does not apply.

## Identity

- **Name:** <kebab-case-name>
- **Source:** <selector or DOM path on target>
- **Type:** atom / molecule / organism / page section

## Reference

- Screenshot (desktop): `docs/design-references/<name>-desktop.png`
- Screenshot (mobile): `docs/design-references/<name>-mobile.png`
- Source line in `snapshot-desktop.json`: <line or anchor>

## DOM Structure

```html
<!-- exact (or close) HTML structure -->
```

## Computed Styles

Extract via `getComputedStyle` (do not eyeball).

| Property | Desktop value | Mobile value |
|---|---|---|
| display |  |  |
| width / max-width |  |  |
| padding |  |  |
| margin |  |  |
| background |  |  |
| color |  |  |
| font-family |  |  |
| font-size |  |  |
| font-weight |  |  |
| line-height |  |  |
| letter-spacing |  |  |
| border |  |  |
| border-radius |  |  |
| box-shadow |  |  |
| z-index |  |  |
| position |  |  |
| transform |  |  |

## States

| State | Trigger | Visual change |
|---|---|---|
| default |  |  |
| hover |  |  |
| active |  |  |
| focus |  |  |
| disabled |  |  |
| loading |  |  |
| error |  |  |
| empty |  |  |

## Interactions

- Click: <what happens>
- Hover: <transition duration/easing>
- Focus: <focus ring spec>
- Keyboard: <tab order, Enter/Space behavior>
- Scroll-driven (if any): start trigger, end trigger, what changes, what easing

## Responsive Behavior

- Desktop (>=1024px):
- Tablet (768-1023px):
- Mobile (<768px):
- Reflow rules:

## Assets

| Type | Path on target | Local path |
|---|---|---|
| image |  | `public/images/...` |
| video |  | `public/videos/...` |
| svg (inline) |  | `src/components/icons.tsx` |
| frame sequence |  | `public/assets/frames/...` |

## Content (verbatim)

```
<verbatim copy from the target — headings, body text, button labels, captions, alt text>
```

## Accessibility

- ARIA roles / labels:
- Color contrast (foreground/background ratio):
- Keyboard navigation:
- Reduced-motion behavior:

## Implementation Notes

- Target file: `src/components/<name>.tsx`
- Dependencies (libs needed): <e.g. framer-motion, lucide-react>
- Open questions: <anything ambiguous from inspection>
