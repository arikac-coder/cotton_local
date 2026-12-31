library(readxl)
library(lme4)
library(emmeans)
library(multcomp)
library(multcompView)
library(car)
library(ggplot2)
library(dplyr)

#' Read in data from an trai excel file
df <- read_excel("data/trt_yield/npmti_2021_tn.xlsx")

df$PRODUCT <-factor(df$PRODUCT)
df$BLOCK <- factor(df$BLOCK)
df <- df %>% rename("YIELD" = "RAW_YIELD_LB_A")

ggplot(df, aes(x = PRODUCT, y = YIELD)) +
  geom_point(size = 3) +
  geom_boxplot(alpha = 0.2) +
  labs(x = "TREATMENT", y = "YIELD", title = "FUNGICIDE IMPACT ON YIELD") +
  theme_bw(base_size = 13) +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))

ggplot(df, aes(x = BLOCK, y = YIELD)) +
  geom_point(size = 3) +
  geom_boxplot(alpha = 0.2) +
  labs(x = "BLOCK", y = "YIELD", title = "FUNGICIDE IMPACT ON YIELD") +
  theme_bw(base_size = 13) +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))

lm <- lmer(YIELD~PRODUCT+(1|BLOCK), data = df)
summary(lm)
Anova(lm)

plot(resid(lm)~fitted(lm))
abline(h=0)     # funnel shapes or curvature is bad

hist(resid(lm))

qqPlot(resid(lm))  ## residuals should line up pretty closely to the blue line

boxplot(resid(lm) ~ df$PRODUCT)  ## variances should be homogeneous for each group

emmeans <- emmeans(lm, ~PRODUCT)
emmeans
cld <- cld(emmeans, Letters = LETTERS)
cld

cld <- as.data.frame(cld)

ggplot(cld, aes(x = PRODUCT, y = emmean)) +
  geom_point(size = 3) +
  geom_errorbar(aes(ymin = lower.CL, ymax = upper.CL), width = 0.2) +
  geom_text(aes(label = .group, y = upper.CL + 0.002 * max(upper.CL)),
            size = 5, vjust = 0) +
  labs(x = "TREATMENT", y = "ESTIMATED MARGINAL MEAN (YIELD)", title = "FUNGICIDE IMPACT ON YIELD") +
  theme_bw(base_size = 13) +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))


