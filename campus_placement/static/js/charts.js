// Lightweight canvas chart renderer for the Admin Dashboard (no external dependencies).

document.addEventListener('DOMContentLoaded', function () {
    if (!window.dashboardData) return;

    var palette = ['#1d4ed8', '#16a34a', '#dc2626', '#ea580c', '#7c3aed', '#0891b2', '#be185d'];

    drawBarChart('applicationStatusChart', window.dashboardData.applicationStatus, palette);
    drawBarChart('companyWiseChart', window.dashboardData.companyWise, palette);
    drawPieChart('placementStatsChart', window.dashboardData.placementStats, palette);
});

function drawBarChart(canvasId, data, palette) {
    var canvas = document.getElementById(canvasId);
    if (!canvas || !data || !data.labels.length) return;
    var ctx = canvas.getContext('2d');
    var width = canvas.width = canvas.clientWidth;
    var height = canvas.height = canvas.clientHeight || 220;
    ctx.clearRect(0, 0, width, height);

    var padding = 36;
    var maxValue = Math.max.apply(null, data.values.concat([1]));
    var barCount = data.labels.length;
    var barGap = 18;
    var barWidth = (width - padding * 2 - barGap * (barCount - 1)) / barCount;

    ctx.strokeStyle = '#e2e8f0';
    ctx.beginPath();
    ctx.moveTo(padding, height - padding);
    ctx.lineTo(width - 10, height - padding);
    ctx.stroke();

    data.values.forEach(function (value, i) {
        var barHeight = ((height - padding * 2) * value) / maxValue;
        var x = padding + i * (barWidth + barGap);
        var y = height - padding - barHeight;

        ctx.fillStyle = palette[i % palette.length];
        ctx.fillRect(x, y, barWidth, barHeight);

        ctx.fillStyle = '#1e293b';
        ctx.font = '12px Segoe UI, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(value, x + barWidth / 2, y - 6);

        ctx.fillStyle = '#64748b';
        ctx.font = '11px Segoe UI, sans-serif';
        wrapLabel(ctx, String(data.labels[i]), x + barWidth / 2, height - padding + 16, barWidth + barGap);
    });
}

function drawPieChart(canvasId, data, palette) {
    var canvas = document.getElementById(canvasId);
    if (!canvas || !data || !data.labels.length) return;
    var ctx = canvas.getContext('2d');
    var width = canvas.width = canvas.clientWidth;
    var height = canvas.height = canvas.clientHeight || 220;
    ctx.clearRect(0, 0, width, height);

    var total = data.values.reduce(function (a, b) { return a + b; }, 0) || 1;
    var cx = width / 4;
    var cy = height / 2;
    var radius = Math.min(cx, cy) - 10;
    var startAngle = -Math.PI / 2;

    data.values.forEach(function (value, i) {
        var sliceAngle = (value / total) * Math.PI * 2;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.arc(cx, cy, radius, startAngle, startAngle + sliceAngle);
        ctx.closePath();
        ctx.fillStyle = palette[i % palette.length];
        ctx.fill();
        startAngle += sliceAngle;
    });

    var legendX = width / 2 + 10;
    var legendY = 20;
    data.labels.forEach(function (label, i) {
        ctx.fillStyle = palette[i % palette.length];
        ctx.fillRect(legendX, legendY + i * 22, 12, 12);
        ctx.fillStyle = '#1e293b';
        ctx.font = '12px Segoe UI, sans-serif';
        ctx.textAlign = 'left';
        ctx.fillText(label + ' (' + data.values[i] + ')', legendX + 18, legendY + 11 + i * 22);
    });
}

function wrapLabel(ctx, text, x, y, maxWidth) {
    if (ctx.measureText(text).width <= maxWidth) {
        ctx.fillText(text, x, y);
        return;
    }
    var truncated = text;
    while (ctx.measureText(truncated + '…').width > maxWidth && truncated.length > 1) {
        truncated = truncated.slice(0, -1);
    }
    ctx.fillText(truncated + '…', x, y);
}
