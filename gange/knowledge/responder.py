from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from gange.clients.llm_client import llm
from gange.domain.messages import UserMessage, BotMessage
from gange.domain.state import Turn
from gange.knowledge.providers import KnowledgeChunk
from gange.prompts.history_builder import HistoryBuilder
from gange.prompts.loader import load_prompt


class KnowledgeResponder:

    async def respond(self,
                      user_message: UserMessage,
                      turns: list[Turn],
                      chunks: list[KnowledgeChunk]) -> BotMessage:
        prompt_text = load_prompt('knowledge_respond')
        prompt = PromptTemplate.from_template(prompt_text, template_format='jinja2')
        parser = StrOutputParser()
        chain = prompt | llm | parser

        result = await chain.ainvoke(input={
            'user_message': HistoryBuilder.render_user_message(user_message),
            'history': HistoryBuilder.build(turns),
            'knowledge_content': '\n\n'.join([chunk.content for chunk in chunks])
        })

        return BotMessage(text=result)
