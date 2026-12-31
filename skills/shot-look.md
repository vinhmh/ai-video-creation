# Skill: shot look

Goal: every shot has a clear camera, a clear gaze, and light that belongs to the scene.

Read this during plan, generate, and review. Put the look into the shot `prompt`. Do not leave camera, gaze, or light to the model.

## Camera

Write all four in the prompt:

1. Height: low, eye level, or high.
2. Angle: front, three-quarter, profile, or rear three-quarter.
3. Size: wide, medium, or close. Name what must stay in frame at the end.
4. One move only: push-in, pull-back, track, pan, or locked.

Rules:

- For a product or vehicle, keep that object readable in the last frame. A push-in may tighten, but must not crop the product out.
- Vertical 9:16: keep the subject in the middle or lower two-thirds. Do not let a face fill the frame unless the shot is a close-up.
- Do not jump from a face close-up to a distant wide shot unless a new shot is planned for that change.
- Camera height stays the same inside one shot.

## Gaze

Write where each person looks.

- People look at each other, at the product, at the road, or at a named object.
- A driver looks at the road. A passenger looks forward or at the driver.
- Nobody looks into the lens unless the brief asks for it.
- Across a cut, keep the same eyeline logic. If shot 01 ends with two people facing each other, shot 02 must continue that action or show the next clear beat.

## Light

Write time of day, key direction, and the source that motivates it.

- Name one key: left, right, front, back, or overhead.
- Name the source: window, lamp, headlight, shop light, sun.
- Faces need a visible key and a softer fill. Flat beauty light with no shadow looks fake.
- The product needs a highlight that matches the key. Paint and metal should not glow from every side.
- Keep time of day and key direction across shots unless the brief changes location or hour.
- Night scenes still need one readable key on faces and on the product.

## Prompt line

Add one look sentence to every shot prompt:

```text
Camera: eye-level three-quarter medium, slow push-in, keep the full car in frame.
Gaze: man looks at the woman, woman looks at the man, neither looks at the lens.
Light: dusk, warm key from camera-right street lamps, soft fill on faces, highlight along the yellow hood.
```

## Review

Fail the clip if:

- The last frame loses the product or the planned subject.
- The camera height, angle, or move does not match the prompt.
- A person looks into the lens, or a driver looks away from the road with no reason.
- Faces are flatly lit, or the key light flips with no motivated source.
- Time of day or light direction jumps from the previous shot.

On a fail, record the exact look problem in `review.md` and change the prompt before the next take.
