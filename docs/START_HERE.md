# Start here

You have three things:

1. **The research** (`Cartoon_Shorts_Research.pdf`): 31 cartoon shorts with 300 million views, measured. What the hits do, what the flops do.
2. **The system** (`Cartoon_Shorts_System.pdf`): how a short gets made, step by step, with the camera and animation numbers.
3. **The skill** (`rick-style-short`): the folder you give Claude Code so it follows all of it.

## What you need

- **A Windows PC.** It won't work on a phone or tablet, and it's untested on Mac. A computer with an NVIDIA graphics card is much faster.
- **The [Claude desktop app](https://claude.com/download) and a paid Claude plan.** You use the **Code** tab, not the normal chat.
- **Blender 5.3, Python 3 and ffmpeg.** All free. Claude checks for them and offers to install what you're missing.

## Install the skill

1. Put the zip in a new, empty folder.
2. Open the Claude desktop app, click the **Code** tab and pick that folder.
3. Type:

```
Unzip this, read START_HERE.md and set it up for me.
```

4. When it's ready, say:

```
Use the rick-style-short skill. I want to make a cartoon short about a true story. Start with phase 1.
```

**Claude:** to set this up, follow "FIRST RUN" at the top of `rick-style-short/SKILL.md`. Use the folder the user opened.

## What is not in here

- **Textures, skies and props.** They are free on Poly Haven. The skill downloads them for you (about 231 MB) after asking.
- **The cow.** It is a free model by Quaternius. Get an animated cow from quaternius.com and save it as `rick-match/assets/dl_cow/quaternius_cow.glb`.
- **Voice, music and sound.** Use your own voice or any voice tool. Sounds come from freesound.org.
- **The finished Salted Cows pictures.** Its scripts are here to learn from, but its painted signs and props are not, so it will not render as is. You are making your own story anyway.

## Be ready for this

A short takes real render time. Mine took about 5 hours overnight at full size. Test small first, the skill does this for you.

Make your own story and characters. In the research, copies of somebody else's stories got almost no views.
