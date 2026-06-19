import { _t } from "@web/core/l10n/translation";
import { setElementContent } from "@web/core/utils/html";
import { messageActionsRegistry } from "@mail/core/common/message_actions";
import { unwrapContents } from "@html_editor/utils/dom";

messageActionsRegistry.add("insertToComposer", {
    condition: (component) =>
        !!component.props.thread?.aiSpecialActions?.insert &&
        component.store.aiInsertButtonTarget &&
        (
            component.store.aiInsertButtonTarget === component.props.thread.aiChatSource ||
            component.store.env.isSmall
        ) &&
        !component.props.message.isSelfAuthored,
    title: _t("Use this"),
    onClick: (component) => {
        const fragment = document.createDocumentFragment();
        const contentRoot = document.createElement("span");
        contentRoot.setAttribute("InsertorId", "AIInsertion");
        setElementContent(contentRoot, component.props.message.body);
        const paragraphElements = contentRoot.querySelectorAll("p");
        if (paragraphElements.length === 1) {
            unwrapContents(paragraphElements[0]);
        }
        fragment.appendChild(contentRoot);
        component.props.thread.aiSpecialActions.insert(fragment);
        if (component.store.env.isSmall) {
            component.props.thread.closeChatWindow();
        }
    },
    sequence: 10,
});

messageActionsRegistry.add("send-message-direct", {
    condition: (component) =>
        !!component.props.thread?.aiSpecialActions?.sendMessage &&
        !component.props.message.isSelfAuthored,
    title: _t("Send as Message"),
    onClick: (component) => component.props.thread.aiSpecialActions.sendMessage(component.props.message.body),
    sequence: 20,
});

messageActionsRegistry.add("log-note-direct", {
    condition: (component) =>
        !!component.props.thread?.aiSpecialActions?.logNote &&
        !component.props.message.isSelfAuthored,
    title: _t("Log as Note"),
    onClick: (component) => component.props.thread.aiSpecialActions.logNote(component.props.message.body),
    sequence: 25,
});
