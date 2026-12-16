/**
 * Maritime Sea-Lane Router for Indonesia Archipelago
 * Ensures shipping routes follow real sea lanes / straits around islands
 * instead of drawing straight lines across landmasses.
 */
(function (global) {
  // Open-water waypoints (strictly in sea/straits)
  const WAYPOINTS = {
    JAVA_W: [-5.85, 107.15],      // Laut Jawa Barat (utara Jakarta)
    JAVA_C: [-6.35, 110.40],      // Laut Jawa Tengah
    JAVA_E: [-6.95, 113.20],      // Selat Madura / Laut Jawa Timur
    KANGEAN: [-6.75, 116.20],     // Perairan Kangean / Laut Bali Utara
    MAK_S: [-5.45, 118.45],       // Selat Makassar Selatan (barat Makassar)
    MAK_C: [-1.80, 118.35],       // Selat Makassar Tengah
    MAK_N: [1.15, 119.15],        // Selat Makassar Utara
    TARAKAN_E: [3.25, 118.45],    // Laut Sulawesi Barat (Tarakan/Nunukan)
    SUL_N: [1.95, 122.40],        // Laut Sulawesi (utara Gorontalo)
    SUL_NE: [1.85, 125.65],       // Laut Maluku Utara (timur Bitung/Tahuna)
    FLORES_W: [-7.65, 119.60],    // Laut Flores Barat (utara Reo)
    FLORES_E: [-7.60, 122.70],    // Laut Flores Timur (utara Ende/Larantuka)
    SAWU_S: [-9.85, 122.10],      // Laut Sawu (antara Sumba-Kupang)
    TIMOR_W: [-9.10, 124.60],     // Selat Ombai / Laut Timor Barat
    TIMOR_E: [-8.45, 126.75],     // Perairan Wetar / Kisar / Moa
    BONE_S: [-5.55, 121.25],      // Teluk Bone Selatan / Selayar
    TOLO_E: [-2.20, 123.30],      // Teluk Tolo / Laut Banda Barat Laut (Kolonedale/Bobong)
    BANDA_W: [-5.05, 124.40],     // Laut Banda Barat (Wanci/Buton)
    BANDA_C: [-4.55, 127.60],     // Laut Banda Tengah (selatan Ambon/Buru)
    BANDA_E: [-5.85, 131.05],     // Laut Banda Timur (barat Tual/Saumlaki)
    SERAM_W: [-2.85, 126.85],     // Laut Seram Barat (utara Buru/Namlea)
    SERAM_E: [-2.55, 130.15],     // Laut Seram Timur (antara Seram & Misool)
    HALM_W: [0.75, 126.95],       // Laut Maluku (barat Tidore/Jailolo)
    HALM_N: [2.45, 128.65],       // Utara Morotai/Halmahera
    HALM_NE: [1.30, 129.30],      // Timur laut Halmahera
    HALM_E: [0.35, 129.35],       // Laut Halmahera (timur Weda, barat Sorong)
    SORONG_N: [-0.45, 131.15],    // Perairan utara Sorong / Raja Ampat
    SORONG_NE: [-0.30, 132.45],   // Utara Kepala Burung Papua Barat
    PAPUA_NW: [-0.35, 133.85],    // Samudra Pasifik utara Manokwari
    CEND_N: [-1.45, 135.85],      // Teluk Cenderawasih Utara (Biak)
    CEND_S: [-2.75, 135.75],      // Teluk Cenderawasih Selatan (Nabire)
    PAPUA_NE: [-1.85, 139.65],    // Samudra Pasifik utara Jayapura
    BERAU_W: [-3.15, 131.85],     // Laut Seram / barat Fakfak
    FAKFAK_S: [-3.95, 133.05],    // Selatan Semenanjung Fakfak
    KAIMANA_S: [-4.15, 134.30],   // Selatan Kaimana
    ARAFURA_W: [-5.75, 133.45],   // Laut Arafura Barat (Tual/Elat/Dobo)
    ARAFURA_C: [-6.45, 136.45],   // Laut Arafura Tengah (Timika/Agats)
    DOLOK_W: [-7.55, 137.05],     // Barat Laut Pulau Dolok
    DOLOK_SW: [-8.65, 137.55],    // Barat Daya Tanjung Vals (Pulau Dolok)
    ARAFURA_E: [-8.78, 139.25],   // Laut Arafura Timur (selatan Merauke)
  };

  // Undirected open-water sea-lane edges
  const SEA_EDGES = [
    ["JAVA_W", "JAVA_C"],
    ["JAVA_C", "JAVA_E"],
    ["JAVA_E", "KANGEAN"],
    ["KANGEAN", "MAK_S"],
    ["KANGEAN", "FLORES_W"],
    ["MAK_S", "MAK_C"],
    ["MAK_S", "FLORES_W"],
    ["MAK_S", "BONE_S"],
    ["MAK_C", "MAK_N"],
    ["MAK_N", "TARAKAN_E"],
    ["MAK_N", "SUL_N"],
    ["SUL_N", "SUL_NE"],
    ["SUL_NE", "HALM_W"],
    ["SUL_NE", "HALM_N"],
    ["FLORES_W", "FLORES_E"],
    ["FLORES_W", "SAWU_S"],
    ["FLORES_E", "BONE_S"],
    ["FLORES_E", "BANDA_W"],
    ["FLORES_E", "TIMOR_W"],
    ["SAWU_S", "TIMOR_W"],
    ["TIMOR_W", "TIMOR_E"],
    ["TIMOR_E", "BANDA_E"],
    ["TIMOR_E", "BANDA_C"],
    ["BONE_S", "BANDA_W"],
    ["BANDA_W", "TOLO_E"],
    ["BANDA_W", "BANDA_C"],
    ["TOLO_E", "SERAM_W"],
    ["TOLO_E", "HALM_W"],
    ["SERAM_W", "BANDA_C"],
    ["SERAM_W", "SERAM_E"],
    ["SERAM_W", "HALM_W"],
    ["BANDA_C", "BANDA_E"],
    ["BANDA_C", "SERAM_E"],
    ["BANDA_E", "ARAFURA_W"],
    ["BANDA_E", "BERAU_W"],
    ["SERAM_E", "BERAU_W"],
    ["SERAM_E", "HALM_E"],
    ["SERAM_E", "SORONG_N"],
    ["HALM_W", "HALM_N"],
    ["HALM_N", "HALM_NE"],
    ["HALM_NE", "HALM_E"],
    ["HALM_E", "SORONG_N"],
    ["SORONG_N", "SORONG_NE"],
    ["SORONG_NE", "PAPUA_NW"],
    ["PAPUA_NW", "CEND_N"],
    ["CEND_N", "CEND_S"],
    ["CEND_N", "PAPUA_NE"],
    ["BERAU_W", "FAKFAK_S"],
    ["FAKFAK_S", "KAIMANA_S"],
    ["FAKFAK_S", "ARAFURA_W"],
    ["KAIMANA_S", "ARAFURA_W"],
    ["KAIMANA_S", "ARAFURA_C"],
    ["ARAFURA_W", "ARAFURA_C"],
    ["ARAFURA_C", "DOLOK_W"],
    ["DOLOK_W", "DOLOK_SW"],
    ["DOLOK_SW", "ARAFURA_E"],
  ];

  // Coastal sea-gate waypoint(s) for each of the 39 ports
  const PORT_GATES = {
    TJP: ["JAVA_W"],
    TPR: ["JAVA_E"],
    MKS: ["MAK_S"],
    TRK: ["TARAKAN_E"],
    NNK: ["TARAKAN_E"],
    BTG: ["SUL_NE"],
    THN: ["SUL_NE"],
    KLD: ["TOLO_E"],
    BBG: ["TOLO_E", "SERAM_W"],
    REO: ["FLORES_W"],
    END: ["FLORES_E", "SAWU_S"],
    LRT: ["FLORES_E"],
    KPG: ["SAWU_S", "TIMOR_W"],
    KLB: ["TIMOR_W"],
    WNC: ["BANDA_W"],
    NML: ["SERAM_W", "BANDA_C"],
    NMR: ["BANDA_C"],
    AMB: ["BANDA_C"],
    KSR: ["TIMOR_E"],
    MOA: ["TIMOR_E"],
    SML: ["BANDA_E", "ARAFURA_W"],
    TUL: ["ARAFURA_W", "BANDA_E"],
    ELT: ["ARAFURA_W"],
    DBO: ["ARAFURA_W"],
    TDR: ["HALM_W"],
    JLL: ["HALM_W"],
    GLL: ["HALM_N"],
    MRT: ["HALM_N"],
    WDA: ["HALM_E"],
    SRG: ["SORONG_N"],
    MKW: ["PAPUA_NW"],
    BIK: ["CEND_N"],
    NBR: ["CEND_S"],
    DPR: ["PAPUA_NE"],
    FKF: ["BERAU_W", "FAKFAK_S"],
    KMN: ["KAIMANA_S"],
    PMK: ["ARAFURA_C"],
    AGT: ["ARAFURA_C"],
    MRK: ["ARAFURA_E"],
  };

  function distSq(a, b) {
    const dLat = a[0] - b[0];
    const dLon = a[1] - b[1];
    return dLat * dLat + dLon * dLon;
  }

  function distEuclid(a, b) {
    return Math.sqrt(distSq(a, b));
  }

  // Build adjacency list once
  const ADJ = {};
  Object.keys(WAYPOINTS).forEach((k) => (ADJ[k] = []));
  SEA_EDGES.forEach(([u, v]) => {
    const w = distEuclid(WAYPOINTS[u], WAYPOINTS[v]);
    ADJ[u].push({ to: v, w });
    ADJ[v].push({ to: u, w });
  });

  function nearestGate(lat, lon) {
    let bestKey = "JAVA_E";
    let bestD = Infinity;
    for (const [k, coord] of Object.entries(WAYPOINTS)) {
      const d = distSq([lat, lon], coord);
      if (d < bestD) {
        bestD = d;
        bestKey = k;
      }
    }
    return [bestKey];
  }

  function shortestWaypointPath(startGates, endGates) {
    const dist = {};
    const prev = {};
    const visited = new Set();
    const queue = [];

    Object.keys(WAYPOINTS).forEach((k) => (dist[k] = Infinity));
    startGates.forEach((g) => {
      dist[g] = 0;
      queue.push(g);
    });

    const endSet = new Set(endGates);

    while (queue.length > 0) {
      let bestIdx = 0;
      for (let i = 1; i < queue.length; i++) {
        if (dist[queue[i]] < dist[queue[bestIdx]]) bestIdx = i;
      }
      const u = queue.splice(bestIdx, 1)[0];
      if (visited.has(u)) continue;
      visited.add(u);
      if (endSet.has(u)) {
        const path = [];
        let cur = u;
        while (cur) {
          path.unshift(cur);
          cur = prev[cur];
        }
        return path;
      }

      for (const edge of ADJ[u] || []) {
        const alt = dist[u] + edge.w;
        if (alt < dist[edge.to]) {
          dist[edge.to] = alt;
          prev[edge.to] = u;
          queue.push(edge.to);
        }
      }
    }
    return [];
  }

  // Smooth intermediate sea waypoints using one pass of Chaikin's corner cutting
  // while keeping exact port endpoints fixed.
  function smoothPath(coords) {
    if (coords.length <= 2) return coords;
    const out = [coords[0]];
    for (let i = 0; i < coords.length - 1; i++) {
      const p0 = coords[i];
      const p1 = coords[i + 1];
      if (i > 0) {
        out.push([0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]]);
      }
      if (i < coords.length - 2) {
        out.push([0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]]);
      }
    }
    out.push(coords[coords.length - 1]);
    return out;
  }

  function getSeaRouteCoords(portA, portB) {
    if (!portA || !portB) return [];
    const startGates = PORT_GATES[portA.port_id] || nearestGate(portA.lat, portA.lon);
    const endGates = PORT_GATES[portB.port_id] || nearestGate(portB.lat, portB.lon);

    // If ports share the exact same local sea gate, a direct coastal line is already in water
    const shared = startGates.some((g) => endGates.includes(g));
    if (shared && distEuclid([portA.lat, portA.lon], [portB.lat, portB.lon]) < 2.2) {
      return [
        [portA.lat, portA.lon],
        [portB.lat, portB.lon],
      ];
    }

    const wpKeys = shortestWaypointPath(startGates, endGates);
    const coords = [[portA.lat, portA.lon]];
    wpKeys.forEach((k) => coords.push(WAYPOINTS[k]));
    coords.push([portB.lat, portB.lon]);
    return smoothPath(coords);
  }

  global.SeaLaneRouter = {
    getSeaRouteCoords,
  };
})(window);
