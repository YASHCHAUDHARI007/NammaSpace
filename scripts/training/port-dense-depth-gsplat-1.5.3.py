"""Hand-port of gsplat-dense-depth.patch onto gsplat 1.5.3 examples (937e299, as on nst-n6). The patch itself targets
1.6.0, whose trainer uses post_processing. Each edit anchors on text that must occur once. Run it inside a COPY of
gsplat-src/examples, never the pipeline's own: python port-dense-depth-gsplat-1.5.3.py
Also logs train/dense_valid_frac and train/rgb_l1loss next to train/dense_depthloss."""
import sys


def edit(path, anchor, new, where="after"):
    s = open(path).read()
    assert s.count(anchor) == 1, f"{path}: anchor found {s.count(anchor)} times: {anchor[:60]!r}"
    s = s.replace(anchor, anchor + new if where == "after" else new + anchor if where == "before" else new)
    open(path, "w").write(s)


C, T = "datasets/colmap.py", "simple_trainer.py"

# Dataset: depth_dir argument, loader, warp/crop like the image, and the batch entry.
edit(C, "        load_depths: bool = False,\n    ):\n", "        load_depths: bool = False,\n        depth_dir: Optional[str] = None,\n    ):\n", "replace")
edit(C, "        self.load_depths = load_depths\n", "        self.depth_dir = depth_dir\n")
edit(C, "    def __len__(self):\n        return len(self.indices)\n", '''
    def _load_dense_depth(self, item: int, height: int, width: int) -> np.ndarray:
        """<depth_dir>/<image name without extension>.npy: camera z-depth in COLMAP units, 0 = no measurement.
        Warped exactly like the image (nearest neighbour), then scaled by the world normalisation."""
        index = self.indices[item]
        stem = os.path.splitext(self.parser.image_names[index])[0]
        depth = np.load(os.path.join(self.depth_dir, stem + ".npy")).astype(np.float32)
        camera_id = self.parser.camera_ids[index]
        if len(self.parser.params_dict[camera_id]) > 0:
            mapx, mapy = self.parser.mapx_dict[camera_id], self.parser.mapy_dict[camera_id]
            depth = cv2.resize(depth, (mapx.shape[1], mapx.shape[0]), interpolation=cv2.INTER_NEAREST)
            depth = cv2.remap(depth, mapx, mapy, cv2.INTER_NEAREST)
            x, y, w, h = self.parser.roi_undist_dict[camera_id]
            depth = depth[y : y + h, x : x + w]
        else:
            depth = cv2.resize(depth, (width, height), interpolation=cv2.INTER_NEAREST)
        assert depth.shape == (height, width), (depth.shape, (height, width))
        return depth * np.linalg.norm(self.parser.transform[:3, 0])
''')
edit(C, "        if self.patch_size is not None:\n            # Random crop.\n",
     "        if self.depth_dir is not None:\n            dense_depth = self._load_dense_depth(item, image.shape[0], image.shape[1])\n\n", "before")
edit(C, "            image = image[y : y + self.patch_size, x : x + self.patch_size]\n",
     "            if self.depth_dir is not None:\n                dense_depth = dense_depth[y : y + self.patch_size, x : x + self.patch_size]\n")
edit(C, '            data["mask"] = torch.from_numpy(mask).bool()\n',
     '        if self.depth_dir is not None:\n            data["dense_depth"] = torch.from_numpy(dense_depth)  # [H, W]\n')

# Trainer: config, dataset argument, batch, render mode, loss, TensorBoard.
edit(T, "    depth_lambda: float = 1e-2\n",
     "    # Dense depth (scripts/training/polycam-depth-for-gsplat.py depths): <image stem>.npy, metres, 0 = none\n"
     "    depth_dir: Optional[str] = None\n    dense_depth_lambda: float = 1e-2\n")
edit(T, "            load_depths=cfg.depth_loss,\n", "            depth_dir=cfg.depth_dir,\n")
edit(T, '                depths_gt = data["depths"].to(device)  # [1, M]\n',
     '            if cfg.depth_dir is not None:\n                dense_depths_gt = data["dense_depth"].to(device)  # [1, H, W]\n')
edit(T, '                render_mode="RGB+ED" if cfg.depth_loss else "RGB",\n',
     '                render_mode="RGB+ED" if cfg.depth_loss or cfg.depth_dir is not None else "RGB",\n', "replace")
edit(T, "            if cfg.depth_loss:\n                # query depths from depth map\n", '''            if cfg.depth_dir is not None:
                # Dense depth: L1 on disparity over measured pixels, down-weighted at image edges.
                pred_depths = depths[..., 0]  # [1, H, W]
                valid = (dense_depths_gt > 0) & (pred_depths > 0)
                gray = pixels.mean(dim=-1)
                edge_x = F.pad((gray[:, :, 1:] - gray[:, :, :-1]).abs(), (0, 1))
                edge_y = F.pad((gray[:, 1:, :] - gray[:, :-1, :]).abs(), (0, 0, 0, 1))
                disp_err = (1.0 / pred_depths.clamp_min(1e-6) - 1.0 / dense_depths_gt.clamp_min(1e-6)).abs()
                weighted = torch.exp(-(edge_x + edge_y)) * disp_err * valid
                dense_depthloss = weighted.sum() / valid.sum().clamp_min(1) * self.scene_scale  # 0, not NaN, if none valid
                dense_valid_frac = valid.float().mean()
                loss += dense_depthloss * cfg.dense_depth_lambda
''', "before")
edit(T, '                    self.writer.add_scalar("train/depthloss", depthloss.item(), step)\n',
     '                if cfg.depth_dir is not None:\n'
     '                    self.writer.add_scalar("train/dense_depthloss", dense_depthloss.item(), step)\n'
     '                    self.writer.add_scalar("train/dense_valid_frac", dense_valid_frac.item(), step)\n'
     '                    self.writer.add_scalar("train/rgb_l1loss", l1loss.item(), step)\n')
print("ported")
