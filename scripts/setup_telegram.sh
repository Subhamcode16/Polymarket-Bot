#!/bin/bash
# Setup Telegram notifications for POLYREC Monitor

echo "🔧 POLYREC Telegram Setup"
echo "=========================="
echo ""
echo "To enable Telegram notifications, you need:"
echo "1. A Telegram Bot Token (from BotFather)"
echo "2. Your Telegram Chat ID"
echo ""
echo "How to get these:"
echo "  • Open Telegram and search for @BotFather"
echo "  • Send /newbot and follow instructions"
echo "  • Copy the token (looks like: 123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11)"
echo "  • Save the token somewhere safe"
echo ""
echo "  • Send a message to your new bot"
echo "  • Go to: https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates"
echo "  • Look for 'chat': { 'id': <YOUR_CHAT_ID> }"
echo "  • Copy the chat ID (a long number)"
echo ""
echo "=========================="
echo ""
echo "Enter your Telegram Bot Token (or press Enter to skip):"
read -r BOT_TOKEN

if [ -z "$BOT_TOKEN" ]; then
    echo "⚠️ Skipping Telegram setup"
    exit 0
fi

echo "Enter your Telegram Chat ID:"
read -r CHAT_ID

if [ -z "$CHAT_ID" ]; then
    echo "❌ Chat ID required"
    exit 1
fi

# Add to .env file
ENV_FILE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/.env"

if grep -q "^TELEGRAM_BOT_TOKEN=" "$ENV_FILE"; then
    sed -i "s|^TELEGRAM_BOT_TOKEN=.*|TELEGRAM_BOT_TOKEN=$BOT_TOKEN|" "$ENV_FILE"
else
    echo "TELEGRAM_BOT_TOKEN=$BOT_TOKEN" >> "$ENV_FILE"
fi

if grep -q "^TELEGRAM_CHAT_ID=" "$ENV_FILE"; then
    sed -i "s|^TELEGRAM_CHAT_ID=.*|TELEGRAM_CHAT_ID=$CHAT_ID|" "$ENV_FILE"
else
    echo "TELEGRAM_CHAT_ID=$CHAT_ID" >> "$ENV_FILE"
fi

echo ""
echo "✅ Telegram setup complete!"
echo ""
echo "To start receiving notifications:"
echo "  ./bot_control.sh monitor-start"
echo ""
echo "To verify it works, the monitor will send a test notification"
echo "and begin watching for market detection and trade execution."
