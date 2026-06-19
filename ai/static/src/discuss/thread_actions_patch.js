import { threadActionsRegistry } from "@mail/core/common/thread_actions";

const allowedOnAiChat = new Set(["close", "fold-chat-window", "expand-discuss"]);

for (const [actionId, action] of threadActionsRegistry.getEntries()) {
    const originalCondition = action.condition;
    action.condition = (component) => {
        if (component?.thread?.channel_type === "ai_chat" && !allowedOnAiChat.has(actionId)) {
            return false;
        }
        return originalCondition ? originalCondition(component) : true;
    };
}
