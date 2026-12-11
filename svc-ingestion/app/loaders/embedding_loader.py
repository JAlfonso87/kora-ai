from app._db.pool import pool


class EMBLoader():
    def upload(self, upload_arguments, batch_size: int = 100) -> int:
        if batch_size < 1:
            raise ValueError("batch_size must be greater than zero.")

        print("<< STARTING EMBEDDING UPLOAD PROCESS >>")
        chunks, metadata = upload_arguments['chunks'], upload_arguments['metadata']

        if not chunks:
            return 0

        document_insertion = """
            INSERT INTO documents (
                filename,
                mime_type,
                source,
                file_type,
                file_size
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING document_id;
        """

        chunk_insertion = """
            INSERT INTO chunks (
                document_id,
                chunk_index,
                content_type,
                text_content
            )
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (document_id, chunk_index)
            DO NOTHING
            RETURNING chunk_id, chunk_index;
        """

        embedding_insertion = """
            INSERT INTO embeddings (
                chunk_id,
                embedding
            )
            VALUES (%s, %s)
            ON CONFLICT (chunk_id)
            DO UPDATE SET
                embedding = EXCLUDED.embedding,
                created_at = NOW();
        """

        processed = 0

        with pool.connection() as conn:
            with conn.transaction():
                with conn.cursor() as cur:
                    document_params = (
                        metadata['file_name'],
                        metadata['mime_type'],
                        metadata['source'],
                        metadata['file_type'],
                        metadata['file_size']
                    )
                    print("<< DOCUMENT PARAMS >>")
                    print(document_params)
                    cur.execute(
                        document_insertion,
                        document_params
                    )

                    result = cur.fetchone()

                    if result is None:
                        raise RuntimeError(
                            "Document insertion returned no ID.")

                    document_id = result[0]

                    for start in range(0, len(chunks), batch_size):
                        batch = chunks[start:start + batch_size]

                        for offset, chunk in enumerate(batch):
                            chunk_index = start + offset + 1

                            chunk_params = (
                                document_id,
                                chunk_index,
                                "plain/txt",
                                chunk['chunk'],
                            )
                            print("<< CHUNK PARAMS >>")
                            print(chunk_params)
                            cur.execute(
                                chunk_insertion,
                                chunk_params
                            )

                            result = cur.fetchone()

                            if result is None:
                                continue

                            chunk_id = result[0]

                            embedding_params = (
                                chunk_id,
                                chunk['embedding'],
                            )
                            print("<< EMBEDDING PARAMS >>")
                            print(embedding_params)
                            cur.execute(
                                embedding_insertion,
                                embedding_params
                            )

                            processed += 1

        print("<< EMBEDDING UPLOAD PROCESS CONCLUDED SUCCESSFULLY >>")
        return processed
