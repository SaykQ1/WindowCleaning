# WINDOW CLEANING CO-OP

## Project Brief & Living GDD --- v0.3

> **IMPORTANT --- READ THIS FIRST**
>
> This is an early project brief and a living design document, **not a
> finalized GDD**. It records the ideas and decisions discussed so far,
> but many systems are still incomplete, untested, and subject to
> change.
>
> **Do not assume every idea below is final. Do not build the entire
> game from this document.** Your first task is to understand the
> concept, inspect the existing Unreal project and available tools,
> identify uncertainties and technical risks, and help establish a
> small, testable prototype plan.
>
> Treat confirmed decisions as the current direction. Treat open
> questions and proposed features as provisional. Ask before making
> major design decisions or introducing systems that are not described
> here.

------------------------------------------------------------------------

# 1. Project Overview

**Working title:** Window Cleaning Co-op\
**Genre:** Cooperative / Incremental / Physics / Simulation\
**Target players:** 1--8 players (design target; multiplayer feasibility
must be tested)\
**Engine:** Unreal Engine 5\
**Camera:** First-person\
**Core concept:** A team of window cleaners works on the exterior of an
enormous skyscraper that rises above the clouds.

Players start together on a suspended maintenance gondola. They use
individual ropes to reach the glass facade, clean it with
mouse-controlled physical tools, earn money, and buy better equipment
together.

The intended experience combines satisfying cleaning, rope-based
movement, high-altitude tension, cooperative teamwork, and unpredictable
physics-driven moments.

## 1.1 Current Design Pillars

1.  **Physical interaction:** Cleaning and movement should feel tangible
    rather than menu-driven.
2.  **Co-op teamwork:** The game is designed around a team that can grow
    to eight players.
3.  **Satisfying progression:** Better equipment should visibly improve
    cleaning speed and coverage.
4.  **Height and tension:** The scale and exposed position of the
    skyscraper are central to the experience.
5.  **Readable controls:** The basic cleaning interaction should remain
    understandable even as equipment improves.

These are current design goals, not validated results.

------------------------------------------------------------------------

# 2. Current Core Gameplay Loop

The current intended loop is:

1.  Players start together on the gondola.
2.  The team moves the gondola to a target cleaning area.
3.  Players use their individual ropes to move away from the gondola and
    reach the glass.
4.  Players clean the glass by moving their cleaning tool with the
    mouse.
5.  Players earn money based on how much they clean.
6.  Completing an entire section grants an additional one-time bonus.
7.  The team spends its shared money on better cleaning equipment.
8.  Players regroup as needed and move the gondola to another area.
9.  The process repeats as the team progresses up the skyscraper.

**Important:** The exact level structure, section layout, pacing, and
long-term progression have not been designed yet.

------------------------------------------------------------------------

# 3. Player Controller --- Current Direction

## 3.1 Camera & Body Position

Current design decisions:

-   The game is first-person.
-   The character faces the skyscraper's glass facade.
-   The character's legs and feet are braced against the glass.
-   The character is suspended outside the building by a rope.
-   The player sees the facade from the character's point of view.

The exact body animation, camera movement, visibility of legs, and
interaction between the body and glass need prototyping.

## 3.2 Proposed Controls

  Input            Intended action
  ---------------- ----------------------------------------------------
  W                Move upward along the facade / rope
  S                Move downward along the facade / rope
  A                Move left
  D                Move right
  Space            Push off the glass with the feet
  Mouse movement   Move the cleaning tool physically across the glass

These are the current intended controls. Their final implementation and
feel are not yet tested.

## 3.3 Rope Movement

-   WASD should control the player's movement while suspended.
-   Movement should have acceleration and physical weight.
-   The rope should react to the player's movement.
-   Rope tension should constrain the player's movement.
-   The player should be able to build and use momentum.

Do not implement this as ordinary free-flying first-person movement. The
rope and the facade relationship are central to the mechanic.

## 3.4 Wall Push & Momentum --- Confirmed Direction

Pressing Space makes the character push away from the glass using their
feet.

Intended behavior:

-   The character pushes away from the facade.
-   The rope limits the maximum distance from the building.
-   Rope tension influences the player's swing and return movement.
-   The push can generate sideways momentum parallel to the facade.
-   Players can use this momentum to reposition and reach other areas of
    the glass.
-   Timing and momentum control should reward practice.

**Important:** The exact forces, movement model, rope simulation, and
collision behavior are open technical questions. Prototype this before
committing to a complex final implementation.

------------------------------------------------------------------------

# 4. Individual Rope System

Current design direction:

-   Each player has an individual rope.
-   Players begin on the shared gondola and can descend using their own
    ropes.
-   Rope movement and tension should be physics-driven.
-   Players can swing and build momentum.
-   The rope must work with the Wall Push & Momentum mechanic.

Still undecided:

-   How rope length is controlled.
-   Maximum rope length.
-   Rope attachment points.
-   Slack and tension behavior.
-   Whether ropes can collide or tangle.
-   How a player recovers after falling or becoming stuck.
-   How rope physics will be replicated in multiplayer.

------------------------------------------------------------------------

# 5. Physical Cleaning System

## 5.1 Core Interaction

Current design decisions:

-   Cleaning is a physical interaction, not a button press that
    instantly completes a window.
-   The mouse controls the movement of the cleaning tool.
-   The tool visibly moves across the glass.
-   The area passed over by the tool becomes clean.
-   Cleaning progress is tracked across the surface.
-   The initial design uses one main dirt type.

The exact surface representation, contact detection, cleaning
resolution, and visual implementation are not decided.

## 5.2 Cleaning Tool Progression

Upgrades should make cleaning faster and cover a larger area. The
fundamental mouse-driven cleaning interaction should remain
recognizable.

------------------------------------------------------------------------

# 6. Gondola System

## 6.1 Shared Starting Platform

Current design decisions:

-   All players begin on the same maintenance gondola.
-   The gondola is the team's shared base.
-   Players can return to it between tasks.
-   It is the central point for moving between cleaning areas and
    accessing upgrades.

## 6.2 Gondola Controls

The gondola has a physical control panel.

Intended controls:

-   Left and right.
-   Up and down.
-   Operated using physical buttons, a lever, or a similar device.

Intended movement feel:

-   The gondola accelerates rather than moving instantly.
-   When the control is released, it slows down gradually.
-   It can sway slightly while moving.

Still undecided:

-   Exact control device.
-   Who is allowed to operate it.
-   Whether multiple players can use the controls.
-   Movement speed and boundaries.
-   Gondola upgrades.
-   Collision and safety behavior.

------------------------------------------------------------------------

# 7. Economy & Rewards

## 7.1 Cleaning Rewards

Players earn money progressively according to the amount of glass they
clean.

The player should not need to finish an entire window or section to
receive any reward.

## 7.2 Section Completion Bonus

When an entire designated section has been cleaned, the team receives a
larger, one-time completion bonus.

This is separate from the money earned during cleaning.

## 7.3 Shared Economy

Current decisions:

-   All money goes into one shared team pool.
-   There is no separate personal wallet in the current design.
-   Upgrades are purchased with shared money.
-   Every player's cleaning contributes to team progression.

Exact reward amounts, prices, and balancing are not designed yet.

------------------------------------------------------------------------

# 8. Equipment & Upgrade Direction

## 8.1 Upgrade Rules

Current decisions:

-   Every player starts with a basic sponge for free.
-   New equipment replaces the previous tool.
-   Players do not carry multiple cleaning tools and switch between them
    in the current design.
-   Better tools should clean faster and cover a larger area.
-   The team purchases upgrades using shared money.

## 8.2 Early Equipment Ideas

This is a concept list, not a finalized upgrade tree.

  Order   Equipment idea                    Intended improvement
  ------- --------------------------------- -----------------------------
  1       Sponge                            Free starting equipment
  2       Small squeegee                    Faster cleaning
  3       Large squeegee                    Wider cleaning coverage
  4       Double-headed squeegee            Greater cleaning efficiency
  5       Rotating brush                    Faster coverage
  6       Electric cleaner                  More advanced cleaning
  7+      Futuristic / experimental tools   Unusual high-tier equipment

Later equipment may become strange, exaggerated, or futuristic. The
exact designs, stats, prices, and order remain open.

------------------------------------------------------------------------

# 9. Multiplayer & Co-op

Target: up to eight players.

Current design direction:

-   All players start on the same gondola.
-   Each player has an individual rope.
-   Players control their own cleaning tools.
-   Players can work on separate areas or cooperate on the same section.
-   Gondola positioning is a shared team task.
-   All players contribute to one shared economy.

**Technical warning:** Eight-player rope physics, character collision,
cleaning surface updates, and gondola movement may be challenging to
replicate reliably. Do not assume a single-player physics prototype will
automatically work in multiplayer.

Multiplayer architecture, hosting, authority, replication, and physics
ownership must be investigated and tested early.

------------------------------------------------------------------------

# 10. World & Art Direction

Current visual concept:

-   An enormous skyscraper extending high above the clouds.
-   Large exterior glass surfaces.
-   Strong sense of height, scale, and exposure.
-   Industrial gondola, ropes, harnesses, and cleaning tools.
-   Clear visual contrast between dirty and clean glass.
-   **Confirmed (developer, 2026-11-03):** the city is New York-like and follows
    Manhattan's real street plan; the city is scenery only (no walking around it),
    but the buildings near the tower must look good, and no city edge may be
    visible from the top.
-   **Confirmed (developer, 2026-11-03):** the shift starts on the street at the
    tower entrance; the team rises with the gondola and cleans the whole building.

The final art style, palette, architecture, environment progression, and
visual effects are not yet defined.

------------------------------------------------------------------------

# 11. Technical Workflow & Tools

Planned development environment:

  Tool                  Intended use
  --------------------- --------------------------------
  Unreal Engine 5       Main game engine
  Vibe UE plugin        AI-assisted Unreal workflow
  OpenSCAD              Parametric 3D modeling
  OpenSCAD MCP Server   AI-assisted access to OpenSCAD
  BOSL2                 OpenSCAD modeling library

The OpenSCAD workflow may be useful for mechanical assets such as
gondola components, rope hardware, brackets, and equipment parts.

**Do not assume these tools are already installed or configured.** First
inspect the available environment and ask if setup information is
missing. Do not modify project settings or install tools without
explaining the proposed changes.

------------------------------------------------------------------------

# 12. Open Design Questions

These questions are intentionally unresolved. Help the developer work
through them instead of silently inventing answers.

### Player & Rope

-   Can players control rope length directly?
-   What are the movement limits?
-   Can ropes collide or tangle?
-   What happens when a player falls?
-   Can teammates rescue each other?

### Gondola

-   Can everyone operate the gondola?
-   Is control assigned to one player?
-   Can multiple players interact with the panel?
-   What are the gondola's movement boundaries?
-   Can the gondola be upgraded?

### Cleaning & Progression

-   How large is a cleaning section?
-   Are sections fixed or procedurally generated?
-   What are the cleaning reward rates?
-   What are the equipment prices?
-   How many floors are planned?
-   Does the skyscraper have an endpoint or endless progression?

### Multiplayer

-   What networking architecture should be used?
-   How will rope physics be synchronized?
-   How will cleaning progress be shared?
-   How will player collision work?
-   What is the session and hosting model?

### Presentation

-   What is the final visual style?
-   What sound design is needed?
-   How should the player's body and legs appear in first-person?
-   What UI is required?

------------------------------------------------------------------------

# 13. Suggested Prototype Roadmap

This is a suggested order for investigation, not a locked production
schedule.

1.  First-person camera and character positioning against a vertical
    glass surface.
2.  Basic rope attachment and movement.
3.  Rope tension, swing, and Space-based wall push.
4.  Sideways momentum along the facade.
5.  Mouse-controlled cleaning tool and a small test glass surface.
6.  Gondola movement with acceleration, gradual stopping, and sway.
7.  Cleaning rewards and section completion bonus.
8.  Shared money and equipment replacement.
9.  Early multiplayer test with two players.
10. Gradually test the intended player count, up to eight.
11. Expand into full skyscraper content and progression.

------------------------------------------------------------------------

# 14. Instructions for the AI Development Assistant

You are helping develop this game in an existing or newly created Unreal
Engine 5 project.

Use this document as an **initial project brief**, not as a complete
specification.

## Before making changes

1.  Inspect the current Unreal project structure and engine version.
2.  Identify which relevant plugins and tools are available, including
    Vibe UE.
3.  Check whether the OpenSCAD MCP Server and BOSL2 workflow are
    configured, if relevant.
4.  Summarize the current project state.
5.  Identify the most important technical risks and missing design
    decisions.
6.  Propose a small first prototype with a clear definition of done.

## Working principles

-   Do not attempt to build the entire game at once.
-   Do not assume unresolved design questions have answers.
-   Do not silently add major mechanics or change confirmed decisions.
-   Explain important technical choices before implementing them.
-   Prefer small, testable steps.
-   Keep the project organized and avoid unnecessary architecture.
-   After each implementation step, report what changed, what works,
    what remains, and how to test it.
-   If a mechanic is technically uncertain, create a focused prototype
    before building dependent systems.
-   Consider multiplayer implications early, especially for rope physics
    and shared cleaning progress.
-   Ask concise clarification questions when a decision materially
    affects implementation.

## First task

**Do not start implementing the full game yet.**

First, inspect the project and give a short assessment:

-   What already exists?
-   What is missing?
-   What technical risks do you see?
-   What should the first playable prototype contain?
-   Which decisions do you need from the developer before starting?

Then wait for approval before making substantial changes.

------------------------------------------------------------------------

**Document version:** v0.3\
**Status:** Early concept / living GDD / prototype planning\
**Reminder:** This document is expected to change as the game is tested
and developed.
