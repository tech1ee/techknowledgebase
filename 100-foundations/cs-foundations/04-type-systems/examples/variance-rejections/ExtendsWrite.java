import java.util.List;
class ExtendsWrite { void bad(List<? extends Number> values) { values.add(1); } }
