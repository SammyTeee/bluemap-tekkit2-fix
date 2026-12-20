(() => {
    let map, group, generation = 0;
    setInterval(async () => {
        const viewer = window.bluemap?.mapViewer;
        const current = viewer?.map;
        if (!current || map === current) return;
        map = current;
        const version = ++generation;
        if (group) {
            group.parent?.remove(group);
            for (const mesh of group.children) {
                mesh.material.map.dispose();
                mesh.material.dispose();
                mesh.geometry.dispose();
            }
        }
        group = new THREE.Group();
        viewer.markers.add(group);
        const response = await fetch("tekkitmap/" + encodeURIComponent(map.data.id) + ".json");
        if (!response.ok) return;
        const signs = await response.json();
        if (version !== generation) return;
        for (const s of signs) {
            const canvas = document.createElement("canvas");
            canvas.width = 256;
            canvas.height = 116;
            const ctx = canvas.getContext("2d");
            ctx.fillStyle = "#bd986a";
            ctx.fillRect(0,0,256,116);
            ctx.fillStyle = "#21180e";
            ctx.font = "bold 21px monospace";
            ctx.textAlign = "center";
            s.lines.forEach((line,i) => ctx.fillText(line,128,24+i*26,246));
            const mesh = new THREE.Mesh(new THREE.PlaneGeometry(.99,.49),
                new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(canvas)}));
            const angle = s.wall ? ({2:Math.PI,3:0,4:-Math.PI/2,5:Math.PI/2}[s.meta] ?? 0) : -s.meta*Math.PI/8;
            const offset = s.wall ? -.37 : .055;
            mesh.rotation.y = angle;
            mesh.position.set(s.x+.5+Math.sin(angle)*offset,s.y+(s.wall?.51:.82),s.z+.5+Math.cos(angle)*offset);
            group.add(mesh);
        }
    }, 1000);
})();
