
function CarouselStats(statistic, doubleRow) {
    const RATING_SCALE = [
        { color: "#FE0E00", wr: 46, wn8: 314 },
        { color: "#FE7903", wr: 48, wn8: 754 },
        { color: "#F8F400", wr: 51, wn8: 1314 },
        { color: "#60FF00", wr: 56, wn8: 1964 },
        { color: "#02C9B3", wr: 63, wn8: 2524 },
        { color: "#D042F3", wr: 100, wn8: Infinity }
    ];


    function getColor(value, metric) {
        if (value === null || !Number.isFinite(value)) {
            return "#FFFFFF";
        }

        for (const level of RATING_SCALE) {
            if (value <= level[metric]) {
                return level.color;
            }
        }

        return "#D042F3";
    }

    let wr = null;
    let wn8 = null;

    if (statistic) {
        const battles = Number(statistic.battlesCount);
        const wins = Number(statistic.winsCount);
        const intCD = Number(statistic.intCD);

        if (
            Number.isFinite(battles) &&
            Number.isFinite(wins) &&
            battles > 0 &&
            wins >= 0 &&
            wins <= battles
        ) {
            wr = Math.round(wins / battles * 100);

            const receivedWn8 = statistic.carouselWn8;

            if (
                typeof receivedWn8 === "number" &&
                Number.isFinite(receivedWn8) &&
                receivedWn8 >= 0
            ) {
                wn8 = Math.round(receivedWn8);
            }
        }
    }

    const wn8Display = wn8 === null
        ? "\u2013"
        : String(wn8);

    const wn8Color = getColor(wn8, "wn8");

    return (0, si.jsxs)("div", {
        className: "carousel-stats " + (
            doubleRow
                ? "carousel-stats-double"
                : "carousel-stats-single"
        ),

        children: [
            wr === null
                ? null
                : (0, si.jsx)("div", {
                    className: "carousel-stats-wr",
                    style: {
                        color: getColor(wr, "wr")
                    },
                    children: wr + "%"
                }),

            doubleRow
                ? (0, si.jsxs)("div", {
                    className: "carousel-stats-wn8",

                    children: [
                        (0, si.jsx)("div", {
                            className: "carousel-stats-label",
                            children: "WN8:"
                        }),

                        (0, si.jsx)("div", {
                            style: {
                                color: wn8Color
                            },
                            children: wn8Display
                        })
                    ]
                })
                : (0, si.jsxs)("div", {
                    className: "carousel-stats-wn8",

                    children: [
                        (0, si.jsx)("span", {
                            className: "carousel-stats-label",
                            children: "WN8:\u00A0"
                        }),

                        (0, si.jsx)("span", {
                            style: {
                                color: wn8Color
                            },
                            children: wn8Display
                        })
                    ]
                })
        ]
    });
}
