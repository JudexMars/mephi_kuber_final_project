package lab.sentiment;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.MatchResult;
import java.util.regex.Pattern;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Component;

@Component
class SentimentModel {
    private static final Pattern WORD = Pattern.compile("\\p{L}+");
    private final Map<String, Map<String, Integer>> counts = new HashMap<>();
    private final Map<String, Integer> totals = new HashMap<>();
    private final Set<String> vocabulary = new HashSet<>();

    SentimentModel() throws IOException {
        var corpus = new ClassPathResource("training.tsv");
        try (var reader = new BufferedReader(new InputStreamReader(corpus.getInputStream(), StandardCharsets.UTF_8))) {
            for (String line; (line = reader.readLine()) != null;) {
                String[] example = line.split("\\t", 2);
                String label = example[0];
                var frequencies = counts.computeIfAbsent(label, unused -> new HashMap<>());
                for (String word : words(example[1])) {
                    frequencies.merge(word, 1, Integer::sum);
                    totals.merge(label, 1, Integer::sum);
                    vocabulary.add(word);
                }
            }
        }
    }

    // Multinomial naive Bayes with uniform class priors and add-one smoothing.
    String predict(String text) {
        List<String> known = words(text).stream().filter(vocabulary::contains).toList();
        double best = Double.NEGATIVE_INFINITY;
        String prediction = "neutral";
        for (var entry : counts.entrySet()) {
            String label = entry.getKey();
            double denominator = totals.get(label) + vocabulary.size();
            double score = 0;
            for (String word : known) {
                int count = entry.getValue().getOrDefault(word, 0);
                score += Math.log((count + 1) / denominator);
            }
            if (score > best) {
                best = score;
                prediction = label;
            } else if (score == best) {
                prediction = "neutral";
            }
        }
        return prediction;
    }

    private static List<String> words(String text) {
        return WORD.matcher(text.toLowerCase(Locale.ROOT)).results().map(MatchResult::group).toList();
    }
}
