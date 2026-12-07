package lab.sentiment;

import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@SpringBootApplication
@RestController
public class SentimentApplication {
    private static final Logger log = LoggerFactory.getLogger(SentimentApplication.class);
    private final SentimentModel model;

    public SentimentApplication(SentimentModel model) {
        this.model = model;
    }

    public static void main(String[] args) {
        SpringApplication.run(SentimentApplication.class, args);
    }

    @GetMapping("/api/sentiment")
    public Map<String, String> sentiment(@RequestParam String text) {
        if (text.isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Expected nonblank text");
        }
        String result = model.predict(text);
        log.atInfo().addKeyValue("sentiment", result).log("Sentiment classified");
        return Map.of("sentiment", result);
    }
}
