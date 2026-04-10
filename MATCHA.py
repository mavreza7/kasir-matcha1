from flask import Flask, render_template_string, request, send_file
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from datetime import datetime
import io

app = Flask(__name__)

menu = {
    "MATCHA LATTE": {"harga": 12000, "hpp": 6459},
    "MATCHA PINKBERY": {"harga": 12000, "hpp": 6543},
    "MATCHA ORIGINAL": {"harga": 10000, "hpp": 4933},
    "MATCHA SEASALT": {"harga": 15000, "hpp": 8599},
}

for nama in menu:
    menu[nama]["untung"] = menu[nama]["harga"] - menu[nama]["hpp"]


def rupiah(angka):
    return f"Rp{angka:,.0f}".replace(",", ".")


HTML = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Kasir Matcha Kyoto</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body {
            background: url('https://images.unsplash.com/photo-1509042239860-f550ce710b93') no-repeat center center fixed;
            background-size: cover;
            color: #ffffff;
        }
        body::before {
            content: '';
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.6);
            z-index: -1;
        }
        .card { background: rgba(30,41,59,0.85); border-radius: 15px; color: #ffffff; }
        .btn-custom { background: #22c55e; border: none; }
        .btn-custom:hover { background: #16a34a; }
    </style>
</head>
<body style="
<div class="container py-5">
    <h2 class="text-center mb-4">🍵 Kasir Matcha Kyoto</h2>

    <div class="card p-4 shadow">
        <form method="POST">
            <div class="row">
                {% for nama in menu %}
                <div class="col-md-6 mb-3">
                    <label class="form-label">{{nama}}</label>
                    <input type="number" class="form-control" name="{{nama}}" value="0" min="0" required>
                </div>
                {% endfor %}
            </div>
            <div class="text-center">
                <button class="btn btn-custom px-4 py-2">Hitung</button>
            </div>
        </form>
    </div>

    {% if hasil %}
    <div class="row mt-4">
        <div class="col-md-4">
            <div class="card p-3 text-center">
                <h5>Total Penjualan</h5>
                <h3>{{hasil.penjualan}}</h3>
            </div>
        </div>
        <div class="col-md-4">
            <div class="card p-3 text-center">
                <h5>Total Untung</h5>
                <h3>{{hasil.untung}}</h3>
            </div>
        </div>
        <div class="col-md-4">
            <div class="card p-3 text-center">
                <h5>Total Modal</h5>
                <h3>{{hasil.modal}}</h3>
            </div>
        </div>
    </div>

    <div class="text-center mt-4">
        <a href="/download" class="btn btn-warning">Download PDF</a>
    </div>
    {% endif %}
</div>
</body>
</html>
"""

cache = {}

@app.route("/", methods=["GET", "POST"])
def index():
    hasil = None

    if request.method == "POST":
        total_penjualan = 0
        total_untung = 0
        detail = []

        for nama in menu:
            jumlah = int(request.form[nama])
            harga = menu[nama]["harga"]
            hpp = menu[nama]["hpp"]
            untung = menu[nama]["untung"]

            total_harga = harga * jumlah
            total_untung_menu = untung * jumlah
            total_hpp = hpp * jumlah

            total_penjualan += total_harga
            total_untung += total_untung_menu

            detail.append([
                nama, jumlah,
                rupiah(harga), rupiah(hpp), rupiah(untung),
                rupiah(total_harga), rupiah(total_untung_menu), rupiah(total_hpp)
            ])

        modal = total_penjualan - total_untung

        cache['data'] = (total_penjualan, total_untung, modal, detail)

        hasil = {
            'penjualan': rupiah(total_penjualan),
            'untung': rupiah(total_untung),
            'modal': rupiah(modal)
        }

    return render_template_string(HTML, menu=menu, hasil=hasil)


@app.route("/download")
def download():
    if 'data' not in cache:
        return "Tidak ada data"

    total_penjualan, total_untung, modal, detail = cache['data']

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Laporan Harian", styles['Title']))
    elements.append(Paragraph(datetime.now().strftime("%Y-%m-%d %H:%M"), styles['Normal']))
    elements.append(Spacer(1, 12))

    data = [["Menu","Qty","Harga","HPP","Untung","Total","Untung Total","Modal"]]
    data.extend(detail)

    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('GRID', (0,0), (-1,-1), 1, colors.black)
    ]))

    elements.append(table)
    elements.append(Spacer(1, 20))

    elements.append(Paragraph(f"Total Penjualan: {rupiah(total_penjualan)}", styles['Heading2']))
    elements.append(Paragraph(f"Total Untung: {rupiah(total_untung)}", styles['Heading2']))
    elements.append(Paragraph(f"Total Modal: {rupiah(modal)}", styles['Heading2']))

    doc.build(elements)
    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name="laporan.pdf", mimetype='application/pdf')


if __name__ == "__main__":
    app.run(debug=True)
