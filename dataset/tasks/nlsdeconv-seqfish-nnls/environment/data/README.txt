deconv_input.npz keys:
  st    int32 (71, 2000)  spot x gene raw counts
  sc    int32 (n_cells, 2000)  cell x gene raw counts
  y     <U str (n_cells,)  reference cell-type label per cell
  genes <U str (2000,)  gene symbols, same column order for st and sc
spots.csv: x,y coordinates for the 71 spots, in the same row order as st.
