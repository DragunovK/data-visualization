from collections import Counter
import string


class TFIDF(Counter):
    """ TFIDF is used to filter out most common terms in corpus, so that top terms are not just
    pronouns and articles. It ranks each term by its frequency in the genre divided by its frequency in the corpus.
    
    In vanilla TFIDF ranking is in range 0 to 1. Here the ranking is capped at 0.9 on top to filter out super rare terms,
    and by rank running average at the bottom. 
    
    Using running average allows more accurate cutoff of super common corpus terms from the ones we need: somewhat common, 
    but more unique to the genre.
    """

    def _tokenize(self, text):
        """ Tokenize input, remove all punctuation and non-ascii terms
        """
        punctuation = string.punctuation.replace("'", "") + "“”"
        remove_punct = str.maketrans("", "", punctuation)

        tokens = text.lower().translate(remove_punct).split()
        tokens = [token for token in tokens if token.isascii()]

        return tokens

    def __init__(self, corpus):
        super().__init__(self._tokenize(corpus))

    def rank_terms(self, genre):
        genre_words = self._tokenize(genre)
        word_counts = Counter(genre_words)

        running_avg_s, running_avg_d = 0, 0
        corpus_ratio = len(word_counts) / len(self)

        for word in word_counts:
            word_count = word_counts[word]
            word_rank = word_count / self[word]

            running_avg_s += word_rank
            running_avg_d += 1
            running_avg = running_avg_s / running_avg_d
            lower_rank_cutoff = running_avg + 0.08 * corpus_ratio

            if word_rank > 0.9 or word_rank < lower_rank_cutoff:
                word_counts[word] = (0, word_rank)
            else:
                word_counts[word] = (word_count, word_rank)

        return word_counts

    def top_n_terms(self, n, genre):
        terms_ranked = self.rank_terms(genre)
        n_terms_sorted = sorted(terms_ranked.items(), key=lambda i: i[1], reverse=True)[:n]

        result = {term[0]: term[1][0] for term in n_terms_sorted}
        return result
