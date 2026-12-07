// Предпросмотр отдельной геометрии в правой руке; не часть игровой модели.
async function attachHarpoonPreview() {
  const response = await fetch('../models/drowned_sinew_harpoon.geo.json?v=drowned-r2');
  if (!response.ok) throw new Error('Не удалось загрузить модель гарпуна');
  const data = await response.json();
  const geometry = data['minecraft:geometry'][0];
  const texture = pixelTex('../textures/drowned_sinew_harpoon.png?v=drowned-r2');
  const material = new THREE.MeshStandardMaterial({map:texture, roughness:.82, metalness:0, alphaTest:.5});
  disposables.push(texture, material);
  const local = {};
  for (const b of geometry.bones) local[b.name] = {group:new THREE.Group(), pivot:b.pivot || [0,0,0], rot:b.rotation || [0,0,0]};
  for (const b of geometry.bones) {
    const info = local[b.name], parent = b.parent ? local[b.parent] : null;
    const pp = parent ? parent.pivot : [0,0,0];
    info.group.position.set(...info.pivot.map((v,i)=>v-pp[i]));
    setRot(info,info.rot);
    if (parent) parent.group.add(info.group);
    for (const c of b.cubes || []) {
      const mesh = makeCube(c,info.pivot,128,128); mesh.material=material; info.group.add(mesh);
    }
  }
  previewHarpoon = new THREE.Group();
  // Рукоять модели в локальной точке y≈6.35, кисть в y≈-9.5 от плеча.
  previewHarpoon.rotation.x = 100 * Math.PI / 180;
  previewHarpoon.position.set(0, -9.5 - 6.35 * Math.cos(previewHarpoon.rotation.x), -6.35 * Math.sin(previewHarpoon.rotation.x));
  previewHarpoon.add(local.root.group);
  previewHarpoon.visible=false;
  boneMap.rightArm.group.add(previewHarpoon);
}
