# Data

Raw and converted data are not committed (size, and the datasets' own licences).
Only this file lives here in git.

## Samsung INR21700-30T (primary dataset)

1. Download from Mendeley Data: https://data.mendeley.com/datasets/9xyvy2njj3
   ("Download All", then unzip).
2. Put the unzipped folders under `data/raw/samsung_inr21700_30t/`, keeping the
   original subfolders (they usually encode the temperature, e.g. `25degC`).
3. Convert (from the repo root):

   ```
   python -m ctb.convert_kollmeyer data/raw/samsung_inr21700_30t data/processed \
       --cell samsung_inr21700_30t --source kollmeyer_mendeley_9xyvy2njj3
   ```

4. Look at the output. Every line should show a sensible test type. A line
   ending in `WARNING: current sign looks inverted` means the converter's
   assumption about the sign is wrong for that file. Re-run with `--no-flip`
   and tell Claude, so the converter can be fixed properly.

## Other datasets (for comparison later)

- Panasonic 18650PF: https://data.mendeley.com/datasets/wykht8y7tg
- LG 18650HG2: https://data.mendeley.com/datasets/b5mj79w5w9

Same steps, with a different `--cell` and `--source`.

Check each dataset's licence on its Mendeley page before sharing any of its
files or derived data outside this repo.
