# Semantic Scene Analyzer: plan for other teams

**Summary**
- What we are building, who it helps, how it works, and what we need from you.
- Built in 18 small steps; each ends with a reviewed change.
- Items marked *(inferred)* come from our reading of the requirements and are still to confirm.

## 1. What and why
- A tool that reads a full video script and splits it into scenes.
- For each scene it proposes a picture description, camera direction, style, duration and importance.
- It feeds the image and video engines, so they get clear, ready-to-use instructions.

## 2. Who uses it
- Pipeline engineers who connect it to the image engine.
- Directors and showrunners who want consistent, complete scene lists.
- QA, who need the same script to give exactly the same result every time.

## 3. How it works
```mermaid
flowchart LR
  A[Script in a JSON file] --> B[Check and clean the text] --> C[Find scene changes with a local AI model] --> D[Describe each scene] --> E[Scene list as JSON]
```

## 4. Capabilities by epic
- Inputs: one JSON file with the whole script, any length that fits on the machine.
- Segmentation: a new scene when the place, the people or the action changes.
- Scene descriptions: clear prompts, camera hints that stay consistent, style tags.
- Output: per-scene duration, total duration, importance weight.
- Quality: runs offline, same input gives the same output, reasonable speed.

## 5. What we need from other teams
- Image engine team: the input format the engine expects *(inferred, Q-12)*.
- Operations: the machine it will run on and its graphics card *(Q-5)*.
- Product: confirm which requirements document is the reference *(Q-1)*.

## 6. Risks and open points
- Two requirement documents disagree on field names and error codes.
- Exact repeatability depends on running on the same machine and model *(Q-16)*.
- Speed targets are placeholders until measured.

## 7. Order and milestones
- Milestone 1: input checking and the first scene list (steps 1-5).
- Milestone 2: full segmentation and long scripts (steps 6-11).
- Milestone 3: rich scene descriptions, weights, speed check (steps 12-18).
