class Buku{
    String id;
    int arrival;
    String condition;
    double needDays;
    int verified;

    String keputusan;
    String alasan;


    //ngebuat object buku
    public Buku(String id, int arrival, String condition, double needDays, int verified) {
        this.id = id;
        this.arrival = arrival;
        this.condition = condition;
        this.needDays = needDays;
        this.verified = verified;
    }
    
}

public class ReuseHubAgent {
}