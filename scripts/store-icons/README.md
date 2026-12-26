# App Store icons

The active icons are symbols in `site/ajrak/store-icons.svg`. The artwork map in `site/ajrak/portfolio.js` associates each link with its symbol ID. Draw each shape in a 64 × 64 viewBox and let the store stylesheet set the line weight and ink colour. Striker 5 uses its own animated SVG.

## Archived 3D miniatures

The old WebPs remain available for reference. The store no longer loads them. Run `bash scripts/store-icons/build.sh` from the repository root to rebuild them, or pass an absolute output folder to review the art separately. This is an offline authoring tool. Pages deployment does not require Blender.

The reference build used Debian 13 on x86-64, Blender 4.3 with NumPy, DejaVu Sans Bold, GCC with OpenMP, Embree 4, libwebp 7, ImageMagick 6 and Node.js. Set `OMP_NUM_THREADS` to change the number of rendering threads.

- `views.txt` lists each atlas slot, initial yaw, camera pitch and output basename. The independent Striker 5 SVG occupies slot 25, which stays blank in the atlas.
- `models.py` defines the solids in Blender, with Z up and the camera facing the negative Y side. Each triangle exports three positions, three smooth normals, RGB and a surface type as 22 floats.
- `render.cpp` traces the triangles under a fixed set of studio lights. Arguments are slot, pixel size, frame count, spatial samples per axis, shadow samples, yaw, pitch, output folder and WebP quality.
- `pack.cjs` packages the 96 transparent frames into a loop. Each frame replaces the previous frame so silhouettes leave no trails. The former design used the still atlas during loading and for reduced motion.
