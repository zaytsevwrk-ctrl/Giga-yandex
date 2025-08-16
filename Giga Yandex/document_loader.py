import os
import logging
import re
from typing import List, Dict, Optional
from gigachat import GigaChat

try:
    import PyPDF2
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    logging.warning("PyPDF2 не установлен. PDF файлы не будут поддерживаться.")

logger = logging.getLogger(__name__)

class DocumentLoader:
    """Класс для загрузки и управления документацией по логистике с AI-поиском"""
    
    def __init__(self, docs_directory: str = "docs", use_ai_search: bool = True):
        self.docs_directory = docs_directory
        self.documents = {}
        self.use_ai_search = use_ai_search
        self.giga_client = None
        self.load_documents()
    
    def _init_giga_client(self):
        """Инициализирует клиент GigaChat для AI-поиска"""
        try:
            api_key = os.getenv("GIGACHAT_API_KEY")
            if api_key:
                self.giga_client = GigaChat(
                    credentials=api_key,
                    verify_ssl_certs=False
                )
                logger.info("GigaChat клиент инициализирован для AI-поиска")
                return True
            else:
                logger.warning("GIGACHAT_API_KEY не найден, AI-поиск отключен")
                return False
        except Exception as e:
            logger.error(f"Ошибка инициализации GigaChat клиента: {e}")
            return False
    
    def load_documents(self):
        """Загружает все документы из директории"""
        try:
            if not os.path.exists(self.docs_directory):
                logger.warning(f"Директория {self.docs_directory} не найдена")
                return
            
            logger.info(f"Загрузка документов из {self.docs_directory}")
            
            for filename in os.listdir(self.docs_directory):
                if filename.endswith(('.txt', '.md', '.docx', '.pdf')):
                    file_path = os.path.join(self.docs_directory, filename)
                    self.load_single_document(filename, file_path)
            
            logger.info(f"Загружено {len(self.documents)} документов")
            
            # Инициализируем AI-клиент если включен AI-поиск
            if self.use_ai_search:
                self._init_giga_client()
            
        except Exception as e:
            logger.error(f"Ошибка загрузки документов: {e}")
    
    def load_single_document(self, filename: str, file_path: str):
        """Загружает отдельный документ"""
        try:
            if filename.endswith('.txt') or filename.endswith('.md'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    self.documents[filename] = {
                        'content': content,
                        'type': 'text',
                        'path': file_path
                    }
                    logger.info(f"Загружен документ: {filename}")
            
            elif filename.endswith('.pdf') and PDF_SUPPORT:
                try:
                    with open(file_path, 'rb') as f:
                        pdf_reader = PyPDF2.PdfReader(f)
                        content = ""
                        
                        # Читаем все страницы PDF
                        for page_num in range(len(pdf_reader.pages)):
                            page = pdf_reader.pages[page_num]
                            page_text = page.extract_text()
                            if page_text:
                                content += f"\n--- Страница {page_num + 1} ---\n"
                                content += page_text
                        
                        if content.strip():
                            self.documents[filename] = {
                                'content': content,
                                'type': 'pdf',
                                'path': file_path,
                                'pages': len(pdf_reader.pages)
                            }
                            logger.info(f"Загружен PDF документ: {filename} ({len(pdf_reader.pages)} страниц)")
                        else:
                            logger.warning(f"PDF файл {filename} не содержит извлекаемого текста")
                            
                except Exception as pdf_error:
                    logger.error(f"Ошибка чтения PDF файла {filename}: {pdf_error}")
            
            elif filename.endswith('.pdf') and not PDF_SUPPORT:
                logger.warning(f"PDF файл {filename} пропущен - PyPDF2 не установлен")
            
        except Exception as e:
            logger.error(f"Ошибка загрузки документа {filename}: {e}")
    
    def extract_keywords(self, query: str) -> List[str]:
        """Извлекает ключевые слова из запроса"""
        # Убираем стоп-слова и знаки препинания
        stop_words = {
            'что', 'как', 'где', 'когда', 'почему', 'зачем', 'какой', 'какая', 'какое', 'какие',
            'нельзя', 'можно', 'нужно', 'должен', 'должна', 'должно', 'должны',
            'в', 'на', 'с', 'по', 'для', 'от', 'до', 'из', 'за', 'под', 'над',
            'и', 'или', 'но', 'а', 'да', 'нет', 'не', 'ни', 'же', 'ли', 'бы',
            'то', 'так', 'вот', 'тут', 'там', 'здесь', 'это', 'тот', 'та', 'те'
        }
        
        # Разбиваем на слова и фильтруем
        words = re.findall(r'\b[а-яё]+\b', query.lower())
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        return keywords
    
    def calculate_relevance(self, content: str, keywords: List[str]) -> float:
        """Вычисляет релевантность документа по ключевым словам"""
        content_lower = content.lower()
        relevance = 0.0
        
        for keyword in keywords:
            # Считаем количество вхождений каждого ключевого слова
            count = content_lower.count(keyword)
            if count > 0:
                relevance += count * 0.1
                
                # Бонус за близость ключевых слов друг к другу
                if len(keywords) > 1:
                    for other_keyword in keywords:
                        if other_keyword != keyword:
                            pos1 = content_lower.find(keyword)
                            pos2 = content_lower.find(other_keyword)
                            if pos1 != -1 and pos2 != -1:
                                distance = abs(pos1 - pos2)
                                if distance < 100:  # Слова близко друг к другу
                                    relevance += 0.2
        
        return relevance
    
    def ai_semantic_search(self, query: str, content: str) -> float:
        """Выполняет семантический поиск с помощью AI"""
        if not self.giga_client:
            return 0.0
        
        try:
            # Создаем улучшенный промпт для AI-анализа
            prompt = f"""Проанализируй, насколько релевантен следующий текст документа для запроса пользователя.

Запрос пользователя: "{query}"

Текст документа:
{content[:1000]}...

Оцени релевантность от 0.0 до 1.0, учитывая:

1. **Прямая релевантность** - содержит ли документ прямую информацию по запросу
2. **Контекстная релевантность** - связан ли документ с темой запроса логически
3. **Практическая применимость** - можно ли использовать информацию для ответа на вопрос
4. **Логические связи** - есть ли в документе информация, которая логически связана с запросом

Критерии оценки:
- 0.0 - совсем не релевантно, нет никакой связи с запросом
- 0.3 - слабо релевантно, минимальная связь с темой
- 0.5 - частично релевантно, есть некоторая полезная информация
- 0.7 - хорошо релевантно, содержит полезную информацию по теме
- 0.9 - очень релевантно, содержит прямую и полезную информацию
- 1.0 - полностью релевантно, идеально отвечает на запрос

Ответь только числом от 0.0 до 1.0, без объяснений."""

            # Отправляем запрос к AI
            logger.info(f"AI-поиск: отправка запроса к GigaChat")
            response = self.giga_client.chat({"messages": [{"role": "user", "content": prompt}]})
            ai_score = response.choices[0].message.content.strip()
            
            # Парсим ответ AI
            try:
                score = float(ai_score)
                if 0.0 <= score <= 1.0:
                    return score
                else:
                    logger.warning(f"AI вернул некорректный скор: {score}")
                    return 0.0
            except ValueError:
                logger.warning(f"Не удалось распарсить ответ AI: {ai_score}")
                return 0.0
                
        except Exception as e:
            logger.error(f"Ошибка AI-поиска: {e}")
            logger.error(f"Тип ошибки AI-поиска: {type(e)}")
            logger.error(f"Детали ошибки AI-поиска: {str(e)}")
            return 0.0
    
    def extract_exact_quotes(self, content: str, query: str, keywords: List[str]) -> List[str]:
        """Извлекает точные цитаты из документа по запросу"""
        quotes = []
        content_lower = content.lower()
        query_lower = query.lower()
        
        # Ищем точные совпадения запроса
        if query_lower in content_lower:
            start_pos = content_lower.find(query_lower)
            quote_start = max(0, start_pos - 100)
            quote_end = min(len(content), start_pos + len(query) + 100)
            quote = content[quote_start:quote_end].strip()
            if quote:
                quotes.append(f"Точное совпадение: {quote}")
        
        # Ищем предложения с ключевыми словами
        sentences = re.split(r'[.!?]+', content)
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:  # Пропускаем слишком короткие предложения
                continue
                
            sentence_lower = sentence.lower()
            # Проверяем, содержит ли предложение ключевые слова
            keyword_count = sum(1 for kw in keywords if kw in sentence_lower)
            
            if keyword_count >= 2:  # Если предложение содержит минимум 2 ключевых слова
                quotes.append(sentence)
        
        # Ищем списки и перечисления
        list_patterns = [
            r'\d+\.\s+[^.\n]+',  # 1. пункт
            r'[-•]\s+[^.\n]+',   # - пункт или • пункт
            r'[а-я]\)\s+[^.\n]+', # а) пункт
            r'[А-Я]\.\s+[^.\n]+'  # А. пункт
        ]
        
        for pattern in list_patterns:
            matches = re.findall(pattern, content)
            if matches:
                # Берем первые 5 элементов списка
                list_items = matches[:5]
                if len(list_items) >= 2:  # Если есть минимум 2 элемента
                    quotes.append(f"Список ({len(list_items)} элементов):")
                    for i, item in enumerate(list_items, 1):
                        quotes.append(f"  {i}. {item.strip()}")
        
        return quotes[:5]  # Возвращаем максимум 5 цитат
    
    def format_document_content(self, content: str, query: str, keywords: List[str]) -> str:
        """Форматирует содержимое документа для показа пользователю"""
        formatted_content = ""
        
        # Извлекаем точные цитаты
        quotes = self.extract_exact_quotes(content, query, keywords)
        
        if quotes:
            formatted_content += "📋 Найденные цитаты и списки:\n\n"
            for i, quote in enumerate(quotes, 1):
                formatted_content += f"{i}. {quote}\n\n"
        
        # Если цитат нет, показываем контекст
        if not formatted_content:
            context = self.find_best_context(content, keywords, query)
            formatted_content += f"📝 Контекст:\n{context}\n\n"
        
        return formatted_content
    
    def search_in_documents(self, query: str) -> List[Dict]:
        """Ищет информацию в документах по запросу с использованием AI"""
        results = []
        keywords = self.extract_keywords(query)
        
        if not keywords:
            keywords = [query.lower()]
        
        for filename, doc_info in self.documents.items():
            content = doc_info['content']
            content_lower = content.lower()
            
            # Проверяем точное совпадение фразы
            exact_match = query.lower() in content_lower
            
            # Вычисляем релевантность по ключевым словам
            keyword_relevance = self.calculate_relevance(content, keywords)
            
            # Если включен AI-поиск, добавляем семантическую релевантность
            ai_relevance = 0.0
            if self.use_ai_search and self.giga_client:
                ai_relevance = self.ai_semantic_search(query, content)
                logger.info(f"AI-релевантность для {filename}: {ai_relevance:.2f}")
            
            # Комбинируем релевантности (AI имеет больший вес)
            if ai_relevance > 0:
                final_relevance = (keyword_relevance * 0.3) + (ai_relevance * 0.7)
            else:
                final_relevance = keyword_relevance
            
            # Если есть точное совпадение, увеличиваем релевантность
            if exact_match:
                final_relevance += 0.5
            
            # Если релевантность выше порога, добавляем в результаты
            if final_relevance > 0.1:
                # Находим лучший контекст для показа
                best_context = self.find_best_context(content, keywords, query)
                
                # Анализируем логические связи в документе
                logical_connections = self.analyze_logical_connections(content, query, keywords)
                
                # Извлекаем точные цитаты
                exact_quotes = self.extract_exact_quotes(content, query, keywords)
                
                # Форматируем содержимое для показа
                formatted_content = self.format_document_content(content, query, keywords)
                
                results.append({
                    'document': filename,
                    'context': best_context,
                    'formatted_content': formatted_content,
                    'exact_quotes': exact_quotes,
                    'relevance': final_relevance,
                    'keyword_relevance': keyword_relevance,
                    'ai_relevance': ai_relevance,
                    'keywords_found': [kw for kw in keywords if kw in content_lower],
                    'exact_match': exact_match,
                    'logical_connections': logical_connections
                })
        
        # Сортируем по релевантности (от большей к меньшей)
        results.sort(key=lambda x: x['relevance'], reverse=True)
        
        # Группируем логически связанные результаты
        results = self.group_logical_results(results)
        
        return results
    
    def analyze_logical_connections(self, content: str, query: str, keywords: List[str]) -> List[str]:
        """Анализирует логические связи в документе"""
        connections = []
        content_lower = content.lower()
        
        # Ищем логические связки и причинно-следственные связи
        logical_patterns = [
            'поэтому', 'следовательно', 'в результате', 'из-за', 'благодаря',
            'в соответствии с', 'согласно', 'на основании', 'в связи с',
            'если', 'то', 'когда', 'тогда', 'при условии'
        ]
        
        for pattern in logical_patterns:
            if pattern in content_lower:
                # Ищем контекст вокруг логической связки
                pos = content_lower.find(pattern)
                start = max(0, pos - 50)
                end = min(len(content), pos + len(pattern) + 50)
                context = content[start:end].strip()
                if context:
                    connections.append(f"Логическая связка '{pattern}': {context}")
        
        # Ищем связанные правила и требования
        rule_patterns = ['правило', 'требование', 'обязательно', 'необходимо', 'должен']
        for pattern in rule_patterns:
            if pattern in content_lower:
                connections.append(f"Правило/требование: найдено слово '{pattern}'")
        
        return connections[:3]  # Возвращаем максимум 3 связи
    
    def group_logical_results(self, results: List[Dict]) -> List[Dict]:
        """Группирует логически связанные результаты"""
        if len(results) <= 1:
            return results
        
        # Простая группировка по типам документов
        grouped = []
        processed = set()
        
        for i, result in enumerate(results):
            if i in processed:
                continue
                
            # Ищем похожие документы
            similar_docs = [result]
            processed.add(i)
            
            for j, other_result in enumerate(results[i+1:], i+1):
                if j in processed:
                    continue
                    
                # Проверяем схожесть по названию или содержанию
                if self.documents_are_similar(result, other_result):
                    similar_docs.append(other_result)
                    processed.add(j)
            
            # Если нашли похожие, группируем их
            if len(similar_docs) > 1:
                # Оставляем самый релевантный, остальные помечаем как связанные
                best = max(similar_docs, key=lambda x: x['relevance'])
                best['related_documents'] = [doc['document'] for doc in similar_docs if doc != best]
                grouped.append(best)
            else:
                grouped.append(result)
        
        return grouped
    
    def documents_are_similar(self, doc1: Dict, doc2: Dict) -> bool:
        """Проверяет, похожи ли документы"""
        # Простая проверка по названию
        name1 = doc1['document'].lower()
        name2 = doc2['document'].lower()
        
        # Проверяем общие слова в названиях
        words1 = set(name1.replace('.', ' ').replace('_', ' ').split())
        words2 = set(name2.replace('.', ' ').replace('_', ' ').split())
        
        common_words = words1.intersection(words2)
        return len(common_words) >= 2  # Если есть минимум 2 общих слова
    
    def find_best_context(self, content: str, keywords: List[str], original_query: str) -> str:
        """Находит лучший контекст для показа"""
        content_lower = content.lower()
        
        # Сначала ищем точное совпадение исходного запроса
        if original_query.lower() in content_lower:
            start_pos = content_lower.find(original_query.lower())
            context_start = max(0, start_pos - 150)
            context_end = min(len(content), start_pos + len(original_query) + 150)
            return content[context_start:context_end]
        
        # Если точного совпадения нет, ищем контекст с максимальным количеством ключевых слов
        best_context = ""
        max_keywords = 0
        
        # Разбиваем контент на части по 200 символов
        chunk_size = 200
        for i in range(0, len(content), chunk_size // 2):  # Перекрытие чанков
            chunk = content[i:i + chunk_size]
            chunk_lower = chunk.lower()
            
            # Считаем количество ключевых слов в чанке
            keywords_in_chunk = sum(1 for kw in keywords if kw in chunk_lower)
            
            if keywords_in_chunk > max_keywords:
                max_keywords = keywords_in_chunk
                best_context = chunk
        
        if best_context:
            return best_context
        
        # Если ничего не нашли, возвращаем начало документа
        return content[:300] + "..." if len(content) > 300 else content
    
    def get_document_summary(self, filename: str) -> Optional[str]:
        """Получает краткое описание документа"""
        if filename in self.documents:
            content = self.documents[filename]['content']
            # Берем первые 200 символов как краткое описание
            return content[:200] + "..." if len(content) > 200 else content
        return None
    
    def list_documents(self) -> List[str]:
        """Возвращает список доступных документов"""
        return list(self.documents.keys())
    
    def reload_documents(self):
        """Перезагружает все документы"""
        self.documents.clear()
        self.load_documents()
    
    def toggle_ai_search(self, enable: bool):
        """Включает/выключает AI-поиск"""
        self.use_ai_search = enable
        if enable and not self.giga_client:
            self._init_giga_client()
        logger.info(f"AI-поиск {'включен' if enable else 'выключен'}")

# Глобальный экземпляр загрузчика документов
document_loader = DocumentLoader()

def get_relevant_documentation(query: str) -> str:
    """Получает релевантную документацию для запроса с AI-поиском"""
    try:
        results = document_loader.search_in_documents(query)
        
        if not results:
            return "Информация по данному вопросу не найдена в имеющейся документации."
        
        # Формируем ответ с найденной информацией
        response = "📋 Найденная информация в документации:\n\n"
        
        for i, result in enumerate(results[:3], 1):  # Показываем максимум 3 результата
            response += f"📄 {result['document']}:\n"
            response += f"   🎯 Общая релевантность: {result['relevance']:.2f}\n"
            
            if 'ai_relevance' in result and result['ai_relevance'] > 0:
                response += f"   🤖 AI-оценка: {result['ai_relevance']:.2f}\n"
                response += f"   🔍 Поиск по ключевым словам: {result['keyword_relevance']:.2f}\n"
            
            if result.get('exact_match'):
                response += f"   ✅ Точное совпадение найдено\n"
            
            if 'keywords_found' in result and result['keywords_found']:
                response += f"   🏷️ Найдены ключевые слова: {', '.join(result['keywords_found'])}\n"
            
            # Показываем логические связи
            if 'logical_connections' in result and result['logical_connections']:
                response += f"   🔗 Логические связи:\n"
                for connection in result['logical_connections']:
                    response += f"      • {connection}\n"
            
            # Показываем связанные документы
            if 'related_documents' in result and result['related_documents']:
                response += f"   📚 Связанные документы: {', '.join(result['related_documents'])}\n"
            
            # Показываем точные цитаты и списки
            if 'exact_quotes' in result and result['exact_quotes']:
                response += f"   📋 Точные цитаты и списки:\n"
                for quote in result['exact_quotes']:
                    response += f"      • {quote}\n"
            
            # Показываем отформатированное содержимое
            if 'formatted_content' in result and result['formatted_content']:
                response += f"\n{result['formatted_content']}"
            else:
                response += f"   📝 Контекст:\n{result['context']}\n\n"
        
        if len(results) > 3:
            response += f"... и еще {len(results) - 3} результатов\n\n"
        
        # Добавляем информацию о типе поиска
        if document_loader.use_ai_search and document_loader.giga_client:
            response += "🤖 Поиск выполнен с использованием AI для лучшего понимания контекста и логических связей.\n\n"
        else:
            response += "🔍 Поиск выполнен по ключевым словам.\n\n"
        
        response += "💡 Используйте эту информацию для логичного и обоснованного ответа на вопрос пользователя."
        return response
        
    except Exception as e:
        logger.error(f"Ошибка поиска в документации: {e}")
        return "Произошла ошибка при поиске в документации."


