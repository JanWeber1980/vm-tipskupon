#!/bin/bash
cd "$(dirname "$0")"

echo "🚀 Starter VM 2026 Tipskupon..."

# Stop eventuelle gamle processer
pkill -f "streamlit run app.py" 2>/dev/null
pkill -f "localhost.run" 2>/dev/null
sleep 1

# Start Streamlit i baggrunden
.venv/bin/python -m streamlit run app.py --server.port 8501 > /tmp/streamlit_vm.log 2>&1 &
STREAMLIT_PID=$!

# Vent til Streamlit er klar
echo "⏳ Venter på Streamlit..."
for i in {1..15}; do
    if curl -s http://localhost:8501 > /dev/null 2>&1; then
        break
    fi
    sleep 1
done

# Start tunnel
echo "🌐 Åbner tunnel..."
ssh -o StrictHostKeyChecking=no -i ~/.ssh/id_ed25519 -R 80:localhost:8501 localhost.run > /tmp/tunnel_vm.log 2>&1 &
sleep 6

# Hent og vis URL
URL=$(grep -o "https://[a-z0-9]*\.lhr\.life" /tmp/tunnel_vm.log | head -1)

if [ -n "$URL" ]; then
    echo ""
    echo "✅ Appen kører!"
    echo ""
    echo "   Din URL: $URL"
    echo ""
    echo "   Del denne med vennerne 👆"
    echo ""
    # Åbn URL i browser
    open "$URL"
else
    echo "⚠️  Tunnel fejlede — prøv at køre scriptet igen"
fi

echo "Tryk Ctrl+C for at lukke alt ned."
echo ""

# Hold scriptet kørende så tunnellen ikke lukker
wait
