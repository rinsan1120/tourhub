async function loadRvPark() {
    const layerName = "RVパーク";
    const color = "#7c3aed";
    const defaultVisible = false;
    mapLayerVisibility[layerName] = defaultVisible;
    const loadingTaskId = "rv-park";
    startMapLoadingTask(loadingTaskId);

    const isSafeUrl = value => /^https?:\/\//i.test(value);

    const buildDescription = p => {
        const lines = [];
        if (p.address) lines.push(String(p.address));

        let fee = "";
        if (p.fee_from !== null && p.fee_from !== undefined && p.fee_from !== "") {
            fee = `料金：${Number(p.fee_from).toLocaleString("ja-JP")}円〜`;
        }
        const feeText = p.fee_text ? String(p.fee_text).trim() : "";
        if (feeText) {
            const feeTextPlain = feeText.replace(/\r\n|\r/g, '\n');
            fee = fee ? `${fee}\n${feeTextPlain}` : feeTextPlain;
        }
        if (fee) lines.push(fee);

        lines.push(`電源：${p.power ? "あり" : "なし"}`);
        lines.push(`ゴミ処理：${p.trash ? "可" : "不可"}`);

        const reserve = [];
        if (p.reserve_web === true) reserve.push("WEB");
        if (p.reserve_phone === true) reserve.push("電話");
        if (p.reserve_mail === true) reserve.push("メール");
        lines.push(`予約：${reserve.length ? reserve.join("・") : "要確認"}`);

        if (p.capacity !== null && p.capacity !== undefined && p.capacity !== "") {
            lines.push(`台数：${p.capacity}台`);
        }
        if (p.url && isSafeUrl(p.url)) {
            lines.push(`公式ページ：${p.url}`);
        }
        if (p.checked) {
            lines.push(`情報確認日：${p.checked}`);
        }
        return lines.join('\n');
    };

    try {
        const res = await fetch('rv-park.geojson');
        const data = await res.json();

        const group = L.markerClusterGroup({
            disableClusteringAtZoom: 10,
            iconCreateFunction: function(cluster) {
                return L.divIcon({
                    html: `<div style="background-color:${color}; color:white; border-radius:50%; width:30px; height:30px; line-height:30px; text-align:center; opacity:0.9; font-size:12px;">${cluster.getChildCount()}</div>`,
                    className: 'marker-cluster-custom',
                    iconSize: L.point(30, 30)
                });
            }
        });
        if (defaultVisible) {
            group.addTo(map);
        }
        layerGroups[layerName] = group;

        updateMapLoadingTask(loadingTaskId, 0, data.features.length);
        registerMapFeatureSource({
            id: "rv-park",
            name: layerName,
            priority: MAP_LAYER_PRIORITY_DEFAULT,
            features: data.features,
            isEligible: () => mapLayerVisibility[layerName] !== false,
            createFeature(f) {
                const c = f.geometry.coordinates;
                const p = f.properties || {};
                const name = p.name || "名称不明";
                const desc = buildDescription(p);

                const marker = L.circleMarker([c[1], c[0]], {
                    radius: 9, fillColor: color, color: "#fff", weight: 2, fillOpacity: 0.9
                });

                marker.bindPopup(createPopupContent(name, c[1], c[0], desc, layerName));
                group.addLayer(marker);
            }
        });
        updateMapLoadingTask(loadingTaskId, data.features.length, data.features.length);

        const legend = document.getElementById('legend-items');

        // IDで重複チェックを行う
        if (!document.getElementById('legend-item-' + layerName)) {
            const item = document.createElement('div');
            item.className = 'legend-item';
            item.id = 'legend-item-' + layerName;
            const checkedAttr = defaultVisible ? ' checked' : '';
            item.innerHTML = `<input type="checkbox"${checkedAttr} onchange="toggleLayer('${layerName}', this.checked)"><span style="background:${color}; width:10px; height:10px; border-radius:50%; display:inline-block; margin-right:6px;"></span><span>${layerName}</span>`;
            legend.appendChild(item);
        }

        finishMapLoadingTask(loadingTaskId);
        requestMapViewportGeneration(true);
    } catch (e) {
        console.error("RVパークデータの読み込みに失敗しました:", e);
        finishMapLoadingTask(loadingTaskId, true);
    }
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadRvPark);
} else {
    loadRvPark();
}
